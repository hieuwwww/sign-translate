import {
  ChangeDetectorRef, Component, computed, CUSTOM_ELEMENTS_SCHEMA, ElementRef, inject, OnDestroy, signal, viewChild,
} from '@angular/core';
import {bootstrapApplication} from '@angular/platform-browser';
import {defineCustomElements} from 'pose-viewer/loader';
import {CameraComponent} from './camera';
import {facePaths} from './contours';

type Player = HTMLPoseViewerElement | HTMLVideoElement;
type Region = 'B' | 'T' | 'N';
const regions = {B: 'Miền Bắc', T: 'Miền Trung', N: 'Miền Nam'};

interface Metadata {
  kind: 'sentence' | 'label' | 'continuous' | 'dictionary' | 'composed';
  entry?: string;
  region?: string | null;
  rule?: 'negative' | 'object' | 'number' | 'question' | 'reduced' | 'literal' | 'corpus';
  parts?: {source: string; label: string; id?: string; signer?: string; region: string | null}[];
  video_id?: string;
  coverage?: {face: number};
  signer: string;
  labels: string[];
  attribution: string;
  frames: number;
}

interface DictionaryEntry {
  id: string;
  word: string;
  description: string;
  tl: string;
  type: number;
  region: Region | null;
  paired?: boolean;
}

interface Preview {
  url: string;
  name: string;
  metadata?: Metadata;
}

const speeds = [0.25, 0.5, 0.75, 1, 1.25, 1.5];
const speedKey = 'vsl.playbackRate';

const faceEdges = facePaths.flatMap(path => path.slice(1).map((to, i) => ({from: path[i], to})));
const contourPoints = new Set(facePaths.flat());

function initialSpeed(): number {
  try {
    const stored = Number(localStorage.getItem(speedKey));
    if (speeds.includes(stored)) return stored;
  } catch { /* Browser storage is optional. */ }
  return 0.75;
}

@Component({
  selector: 'app-translate',
  imports: [CameraComponent],
  templateUrl: './translate.html',
  schemas: [CUSTOM_ELEMENTS_SCHEMA],
})
class TranslateComponent implements OnDestroy {
  readonly examples = ['Mắt tôi bị đau.', 'Tôi không biết.', 'Tôi không uống nước.', 'Cái nào là của bạn?', 'Bác sĩ', 'ông bà', 'cấp cứu'];
  readonly text = signal('');
  readonly region = signal<Region>('B');
  readonly translationText = signal<{gloss: string; words: string[]} | null>(null);
  readonly reverse = signal(false);
  readonly preview = signal<Preview | null>(null);
  readonly entries = signal<DictionaryEntry[]>([]);
  readonly selected = signal<DictionaryEntry | null>(null);
  readonly returnTo = signal<'continuous' | 'preview' | null>(null);
  readonly needsNetwork = computed(() => this.entries().some(e => !e.paired));
  readonly mixed = computed(() => this.preview()?.metadata?.parts?.some(p => p.source === 'QIPEDC'));
  readonly sources = computed(() => {
    const parts = this.preview()?.metadata?.parts ?? [];
    return parts.map(p => p.id ? `${p.label}: QIPEDC ${p.id} (${this.regionTitle(p.region)})`
      : `${p.label}: ViSign ${p.signer} (Thái Nguyên)`).join(' · ');
  });
  readonly pairId = signal('');
  readonly mode = signal<'pose' | 'video'>('pose');
  readonly pairFailed = signal(false);
  readonly displayedEntries = computed(() => {
    const current = this.selected() ?? this.entries().find(e => e.id === this.preview()?.metadata?.entry);
    // Keep the definition of the playing clip next to its caption, above alternatives.
    return current ? [current, ...this.entries().filter(entry => entry !== current)] : this.entries();
  });
  readonly buffering = signal(false);
  readonly videoFailed = signal(false);
  readonly loading = signal(false);
  readonly playing = signal(false);
  readonly speeds = speeds;
  readonly speed = signal(initialSpeed());
  readonly error = signal('');
  readonly invalidText = signal(false);
  readonly dragging = signal(false);
  readonly input = viewChild.required<ElementRef<HTMLTextAreaElement>>('input');
  readonly viewer = viewChild<ElementRef<HTMLPoseViewerElement>>('viewer');
  readonly video = viewChild<ElementRef<HTMLVideoElement>>('video');
  readonly pairedVideo = viewChild<ElementRef<HTMLVideoElement>>('pairedVideo');
  private readonly changes = inject(ChangeDetectorRef);
  private request?: AbortController;
  private playbackTimeout?: ReturnType<typeof setTimeout>;
  private videoTimeout?: ReturnType<typeof setTimeout>;
  private restart?: ReturnType<typeof setTimeout>;
  private atPairEnd = false;
  private pendingSeek?: number;
  private playAttempt = 0;

  private show(blob: Blob, name: string, metadata?: Metadata) {
    this.loading.set(true);
    this.preview.set({url: URL.createObjectURL(blob), name, metadata});
    // The viewer renders bad input as text, without an error event.
    this.playbackTimeout = setTimeout(() => this.playbackError(), 4000);
  }

  private playbackError() {
    this.clearPreview();
    this.error.set('Không phát được tệp pose. Hãy kiểm tra tệp hoặc thử lại.');
  }

  async prepareCanvas(viewer: HTMLPoseViewerElement): Promise<void> {
    const model = await viewer.getPose();
    if (!model || viewer !== this.viewer()?.nativeElement) return;
    // The viewer draws every listed component in image coordinates. World
    // points are hip-relative; keep the frames and original file intact.
    model.header.components = model.header.components.filter(c => c.name !== 'POSE_WORLD_LANDMARKS');
    const face = model.header.components.find(c => c.name === 'FACE_LANDMARKS');
    if (face?.points.length === 468) {
      // Only change the viewer's in-memory drawing data, never the source pose.
      face.limbs = faceEdges;
      // pose-viewer 1.2 decodes a fresh frame on each numeric access. Keep that
      // lazy behaviour instead of materialising hundreds of thousands of joints.
      model.body.frames = new Proxy(model.body.frames, {
        get(frames, key) {
          if (key === 'length') return frames.length;
          if (typeof key !== 'string' || !/^\d+$/.test(key)) return undefined;
          const frame = frames[Number(key)];
          for (const person of frame.people) {
            const points = person['FACE_LANDMARKS'];
            if (!points?.some(point => (point.C ?? 0) > 0)) continue;
            points.forEach((point, index) => { if (!contourPoints.has(index)) point.C = 0; });
            person['POSE_LANDMARKS']?.slice(0, 11).forEach(point => point.C = 0);
          }
          return frame;
        },
      });
    }
    viewer.style.setProperty('--ratio', String(model.header.width / model.header.height));
  }

  async start(preview: Preview) {
    const viewer = this.viewer()?.nativeElement;
    if (!viewer || preview !== this.preview() || !this.loading()) return;
    clearTimeout(this.playbackTimeout);
    try {
      // Stencil componentOnReady can resolve before the second blob finishes
      // loading. Only firstRender$ confirms a decoded frame for this URL.
      const model = await viewer.getPose();
      if (preview !== this.preview()) return;
      const frames = model?.body?.frames?.length;
      if (!(frames > 1) || !(model.body.fps > 0) || (preview.metadata && frames !== preview.metadata.frames)) {
        throw new Error('Invalid pose');
      }
      viewer.playbackRate = this.speed();
      if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
        await viewer.play();
        if (preview !== this.preview()) return;
        this.playing.set(true);
      }
      // Replace the typed query only once the current local file is playable.
      if (!preview.metadata) this.text.set('');
      this.loading.set(false);
      if (preview.metadata && this.request) {
        void this.lookupDictionary(this.text(), this.request);
      }
    } catch {
      if (preview === this.preview()) this.playbackError();
    }
  }

  changeSpeed(value: string): void {
    const rate = Number(value);
    if (!speeds.includes(rate)) return;
    this.speed.set(rate);
    const player = this.activePlayer();
    if (player) player.playbackRate = rate;
    try {
      localStorage.setItem(speedKey, String(rate));
    } catch { /* Keep the in-memory selection for this visit. */ }
  }

  private activePlayer(): Player | undefined {
    if (this.selected()) return this.video()?.nativeElement;
    return this.mode() === 'video' ? this.pairedVideo()?.nativeElement : this.viewer()?.nativeElement;
  }

  private stop(): void {
    ++this.playAttempt;
    clearTimeout(this.restart);
    this.restart = undefined;
    clearTimeout(this.videoTimeout);
    this.buffering.set(false);
    void this.activePlayer()?.pause();
    this.playing.set(false);
  }

  private async play(player: Player): Promise<void> {
    const attempt = ++this.playAttempt;
    if (!this.selected()) this.atPairEnd = false;
    this.playing.set(true);
    try {
      await player.play();
    } catch {
      // A switch or pause rejects a pending HTMLMediaElement.play().
      if (attempt !== this.playAttempt || player !== this.activePlayer()) return;
      if (player instanceof HTMLVideoElement) this.videoError(player);
      else this.playbackError();
    }
  }

  toggle(): void {
    const player = this.activePlayer();
    if (!player || this.loading()) return;
    if (this.playing()) return this.stop();
    if (player.currentTime >= player.duration || (this.atPairEnd && !this.selected())) {
      this.pendingSeek = undefined;
      player.currentTime = 0;
    }
    void this.play(player);
  }

  ended(player: Player): void {
    if (player !== this.activePlayer() || !this.playing() || this.restart !== undefined) return;
    if (player instanceof HTMLVideoElement && !player.ended) return;
    // The MP4 lasts one frame longer than the pose timeline. Pausing cancels
    // the timer but must preserve the completed loop across a mode switch.
    if (this.pairId() && !this.selected()) this.atPairEnd = true;
    // pose-viewer stops its interval past duration but doesn't set paused. Keep
    // the last frame visible and the user's play intent separate for this gap.
    void player.pause();
    if (!(player instanceof HTMLVideoElement)) player.currentTime = player.duration;
    this.restart = setTimeout(() => {
      this.restart = undefined;
      if (player !== this.activePlayer() || !this.playing()) return;
      player.currentTime = 0;
      void this.play(player);
    }, 500);
  }

  switchMode(mode: 'pose' | 'video'): void {
    const viewer = this.viewer()?.nativeElement;
    const video = this.pairedVideo()?.nativeElement;
    if (!viewer || !video || this.selected() || mode === this.mode()) return;
    const resume = this.playing();
    const time = this.restart !== undefined ? 0 : this.pendingSeek ?? this.activePlayer()!.currentTime;
    this.stop();
    this.mode.set(mode);
    this.pendingSeek = undefined;
    if (mode === 'video') {
      this.selectVideo(video, time, resume);
    } else {
      viewer.currentTime = Math.min(time, viewer.duration);
      viewer.playbackRate = this.speed();
      if (resume) void this.play(viewer);
    }
  }

  private selectVideo(video: HTMLVideoElement, time: number, resume: boolean): void {
    this.pendingSeek = time;
    this.playing.set(resume);
    if (this.pairFailed()) return;
    video.playbackRate = this.speed();
    if (video.readyState < video.HAVE_CURRENT_DATA) this.waitForVideo(video);
    if (video.readyState >= video.HAVE_METADATA) this.seekVideo(video);
    if (resume) void this.play(video);
  }

  seekVideo(video: HTMLVideoElement): void {
    // Late metadata from a timed-out load must not consume the retry position.
    if (this.pairFailed() || video !== this.activePlayer() || this.pendingSeek === undefined) return;
    video.currentTime = this.pendingSeek;
    this.pendingSeek = undefined;
  }

  retryPair(): void {
    const video = this.pairedVideo()!.nativeElement;
    this.pairFailed.set(false);
    video.load();
    this.selectVideo(video, this.pendingSeek ?? 0, this.playing());
  }

  videoUrl(entry: DictionaryEntry): string {
    return `https://qipedc.moet.gov.vn/videos/${entry.id}.mp4`;
  }

  watch(entry: DictionaryEntry): void {
    if (this.mode() === 'video') {
      const viewer = this.viewer()!.nativeElement;
      viewer.currentTime = Math.min(viewer.duration, this.pendingSeek ?? this.pairedVideo()!.nativeElement.currentTime);
      this.pendingSeek = undefined;
    }
    this.stop();
    this.releaseVideo(this.video()?.nativeElement);
    this.mode.set('pose');
    this.videoFailed.set(false);
    this.selected.set(entry);
    // Mount and play within this user gesture, including on mobile browsers.
    this.changes.detectChanges();
    const video = this.video()!.nativeElement;
    this.waitForVideo(video);
    void this.play(video);
    video.scrollIntoView({block: 'nearest'});
  }

  private activeVideo(video: HTMLVideoElement): boolean {
    // load() rejects a pending play() before Angular detaches the previous element.
    return video === this.activePlayer() && video.hasAttribute('src');
  }

  waitForVideo(video: HTMLVideoElement): void {
    if (!this.activeVideo(video)) return;
    this.buffering.set(true);
    clearTimeout(this.videoTimeout);
    this.videoTimeout = setTimeout(() => this.videoError(video), 15000);
  }

  syncVideo(video: HTMLVideoElement): void {
    if (!this.activeVideo(video)) return;
    clearTimeout(this.videoTimeout);
    this.buffering.set(false);
  }

  videoError(video: HTMLVideoElement): void {
    if (video === this.pairedVideo()?.nativeElement && video.hasAttribute('src')) {
      // A background error must not stop a pose or a separate dictionary clip.
      this.pairFailed.set(true);
      if (this.activeVideo(video)) {
        this.pendingSeek ??= video.currentTime;
        const resume = this.playing();
        this.stop();
        this.playing.set(resume);
      }
      return;
    }
    if (!this.activeVideo(video)) return;
    this.stop();
    this.releaseVideo(video);
    this.videoFailed.set(true);
  }

  private releaseVideo(video?: HTMLVideoElement): void {
    if (video) {
      video.pause();
      video.removeAttribute('src');
      video.load();
    }
  }

  showPose(): void {
    this.stop();
    this.releaseVideo(this.video()?.nativeElement);
    this.selected.set(null);
    this.videoFailed.set(false);
    const viewer = this.viewer()?.nativeElement;
    if (viewer) viewer.playbackRate = this.speed();
  }

  private clearPreview() {
    clearTimeout(this.playbackTimeout);
    this.request?.abort();
    this.request = undefined;
    this.showPose();
    this.releaseVideo(this.pairedVideo()?.nativeElement);
    this.atPairEnd = false;
    this.pendingSeek = undefined;
    this.mode.set('pose');
    this.pairId.set('');
    this.pairFailed.set(false);
    this.entries.set([]);
    this.returnTo.set(null);
    const current = this.preview();
    if (current) URL.revokeObjectURL(current.url);
    this.preview.set(null);
    this.translationText.set(null);
    this.loading.set(false);
    this.error.set('');
    this.invalidText.set(false);
  }

  edit(text: string) {
    this.clearPreview();
    this.text.set(text);
  }

  regionTitle(code?: string | null): string {
    return code === 'B' || code === 'T' || code === 'N' ? `${regions[code]} (mã ${code})` : 'Không ghi vùng';
  }

  changeRegion(value: string): void {
    if ((value !== 'B' && value !== 'T' && value !== 'N') || value === this.region()) return;
    this.region.set(value);
    // Only refresh submitted text. An open .pose or an unsubmitted draft stays local.
    if (this.request && this.text().trim()) void this.translate();
  }

  swap() {
    this.clearPreview();
    this.dragging.set(false);
    this.reverse.update(value => !value);
  }

  reset() {
    this.edit('');
    this.input().nativeElement.focus();
  }

  submitShortcut(event: KeyboardEvent) {
    if (event.key !== 'Enter' || !event.ctrlKey || event.isComposing || this.loading()) return;
    event.preventDefault();
    void this.translate();
  }

  async translate(entry?: DictionaryEntry): Promise<void> {
    const previous = this.preview()?.metadata?.kind;
    const back = previous === 'dictionary' ? this.returnTo() : previous === 'continuous' ? 'continuous' : 'preview';
    this.clearPreview();
    if (entry && previous) this.returnTo.set(back);
    const text = this.text();
    if (!text.trim()) {
      this.invalidText.set(true);
      this.error.set('Hãy nhập một từ hoặc câu tiếng Việt.');
      this.input().nativeElement.focus();
      return;
    }

    const request = new AbortController();
    this.request = request;
    this.loading.set(true);
    const timeout = setTimeout(() => request.abort(), 15000);
    try {
      const response = await this.post('/api/translate', text, request, entry?.id);
      if (request !== this.request) return;
      if (!response.ok) {
        const body = await response.json();
        if (request !== this.request) return;
        if (response.status === 404 && body.code === 'not_found') {
          void this.lookupDictionary(text, request);
          return;
        }
        if (body.code === 'missing_parts' && typeof body.gloss === 'string' && Array.isArray(body.words)) {
          this.translationText.set({gloss: body.gloss, words: body.words});
        }
        this.error.set(body.message || 'Không thể dịch. Hãy thử lại.');
        this.loading.set(false);
        return;
      }
      const metadata: Metadata = JSON.parse(response.headers.get('X-VSL-Metadata') || 'null');
      if (metadata.video_id) {
        if (!/^[0-9a-f]{64}$/.test(metadata.video_id)) throw new Error('Invalid video ID');
        this.pairId.set(metadata.video_id);
        this.changes.detectChanges(); // start the one preload before reading the pose body
      }
      const blob = await response.blob();
      if (request !== this.request) return;
      const name = metadata.labels.map(label => label.replaceAll('_', ' ')).join(' → ');
      this.show(blob, name, metadata);
    } catch {
      if (request !== this.request) return;
      this.clearPreview();
      this.error.set('Không thể kết nối máy chủ cục bộ. Hãy kiểm tra dịch vụ rồi thử lại.');
    } finally {
      clearTimeout(timeout);
    }
  }

  private post(path: string, text: string, request: AbortController, entry?: string) {
    const headers = new Headers({'Content-Type': 'application/json', 'X-VSL-Playback': 'compose'});
    if (entry) headers.set('X-VSL-Entry', entry);
    return fetch(path, {
      method: 'POST', headers,
      body: JSON.stringify(this.region() === 'B' ? {text} : {text, region: this.region()}), signal: request.signal,
    });
  }

  private async lookupDictionary(text: string, request: AbortController): Promise<void> {
    const timeout = setTimeout(() => request.abort(), 15000);
    try {
      const response = await this.post('/api/dictionary', text, request);
      if (!response.ok) throw new Error('Dictionary unavailable');
      const {source, entries} = await response.json();
      if (request !== this.request) return;
      if (source !== 'QIPEDC' || !Array.isArray(entries) ||
          !entries.every(entry => /^(?:D[0-9]{4,5}|W[0-9]{5,6})[BTN]?$/.test(entry.id) &&
            (entry.region === null || entry.region === this.region()))) {
        throw new Error('Invalid dictionary response');
      }
      this.entries.set(entries);
      if (!entries.length && !this.preview()) {
        this.error.set('Chưa có mẫu cho nội dung này. Hãy thử một câu mẫu hoặc một từ.');
      }
    } catch {
      if (request === this.request) {
        this.error.set('Không tra được QIPEDC. Hãy thử lại hoặc chạy prepare-qipedc và khởi động lại API.');
      }
    } finally {
      clearTimeout(timeout);
      if (request === this.request) this.loading.set(false);
    }
  }

  open(file: File): void {
    this.clearPreview();
    if (!file.name.toLowerCase().endsWith('.pose') || file.size < 16 || file.size > 32 * 1024 * 1024) {
      this.error.set('Hãy chọn một tệp .pose hợp lệ, tối đa 32 MB.');
      return;
    }
    this.show(file, file.name);
  }

  drop(event: DragEvent) {
    event.preventDefault();
    this.dragging.set(false);
    const file = event.dataTransfer?.files[0];
    if (file && !this.reverse()) this.open(file);
  }

  ngOnDestroy() {
    this.clearPreview();
  }
}

defineCustomElements();
void bootstrapApplication(TranslateComponent);
