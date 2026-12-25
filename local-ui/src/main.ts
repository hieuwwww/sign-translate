import {
  ChangeDetectorRef, Component, computed, CUSTOM_ELEMENTS_SCHEMA, ElementRef, inject, OnDestroy, signal, viewChild,
} from '@angular/core';
import {bootstrapApplication} from '@angular/platform-browser';
import {defineCustomElements} from 'pose-viewer/loader';

interface Metadata {
  kind: 'sentence' | 'label';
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
  region: 'B' | null;
}

interface Preview {
  url: string;
  name: string;
  metadata?: Metadata;
}

const speeds = [0.25, 0.5, 0.75, 1, 1.25, 1.5];
const speedKey = 'vsl.playbackRate';

function initialSpeed(): number {
  try {
    const stored = Number(localStorage.getItem(speedKey));
    if (speeds.includes(stored)) return stored;
  } catch { /* Browser storage is optional. */ }
  return 0.75;
}

@Component({
  selector: 'app-translate',
  templateUrl: './translate.html',
  schemas: [CUSTOM_ELEMENTS_SCHEMA],
})
class TranslateComponent implements OnDestroy {
  readonly examples = ['Mắt tôi bị đau.', 'Tôi không biết.', 'Cái nào là của bạn?', 'Bác sĩ', 'ông bà', 'cấp cứu'];
  readonly text = signal('');
  readonly preview = signal<Preview | null>(null);
  readonly entries = signal<DictionaryEntry[]>([]);
  readonly selected = signal<DictionaryEntry | null>(null);
  readonly displayedEntries = computed(() => {
    const current = this.selected();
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
  private readonly changes = inject(ChangeDetectorRef);
  private request?: AbortController;
  private playbackTimeout?: ReturnType<typeof setTimeout>;
  private videoTimeout?: ReturnType<typeof setTimeout>;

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
      if (preview.metadata?.kind === 'label' && this.request) {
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
    const player = this.selected() ? this.video()?.nativeElement : this.viewer()?.nativeElement;
    if (player) player.playbackRate = rate;
    try {
      localStorage.setItem(speedKey, String(rate));
    } catch { /* Keep the in-memory selection for this visit. */ }
  }

  async toggle() {
    const player = this.selected() ? this.video()?.nativeElement : this.viewer()?.nativeElement;
    if (!player || this.loading()) return;
    try {
      if (player.paused) await player.play();
      else await player.pause();
      if (!this.selected() && player === this.viewer()?.nativeElement) this.playing.set(!player.paused);
    } catch {
      if (player === this.video()?.nativeElement) {
        if (player.paused) this.videoError(player);
      } else if (!this.selected() && player === this.viewer()?.nativeElement) {
        this.playbackError();
      }
    }
  }

  videoUrl(entry: DictionaryEntry): string {
    return `https://qipedc.moet.gov.vn/videos/${entry.id}.mp4`;
  }

  watch(entry: DictionaryEntry): void {
    this.resetVideo();
    void this.viewer()?.nativeElement.pause();
    this.selected.set(entry);
    // Mount and play within this user gesture, including on mobile browsers.
    this.changes.detectChanges();
    const video = this.video()!.nativeElement;
    this.waitForVideo(video);
    void this.toggle();
    video.scrollIntoView({block: 'nearest'});
  }

  private activeVideo(video: HTMLVideoElement): boolean {
    // load() rejects a pending play() before Angular detaches the previous element.
    return video === this.video()?.nativeElement && video.hasAttribute('src');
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
    this.playing.set(!video.paused);
  }

  videoError(video: HTMLVideoElement): void {
    if (!this.activeVideo(video)) return;
    this.releaseVideo();
    this.videoFailed.set(true);
  }

  private releaseVideo(): void {
    clearTimeout(this.videoTimeout);
    const video = this.video()?.nativeElement;
    if (video) {
      video.pause();
      video.removeAttribute('src');
      video.load();
    }
    this.buffering.set(false);
    this.playing.set(false);
  }

  private resetVideo(): void {
    this.releaseVideo();
    this.selected.set(null);
    this.videoFailed.set(false);
  }

  showPose(): void {
    this.resetVideo();
    const viewer = this.viewer()?.nativeElement;
    if (viewer) viewer.playbackRate = this.speed();
  }

  private clearPreview() {
    clearTimeout(this.playbackTimeout);
    this.request?.abort();
    this.request = undefined;
    this.resetVideo();
    this.entries.set([]);
    const current = this.preview();
    if (current) URL.revokeObjectURL(current.url);
    this.preview.set(null);
    this.loading.set(false);
    this.error.set('');
    this.invalidText.set(false);
  }

  edit(text: string) {
    this.clearPreview();
    this.text.set(text);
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

  async translate(): Promise<void> {
    this.clearPreview();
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
      const response = await this.post('/api/translate', text, request);
      if (!response.ok) {
        const body = await response.json();
        if (request !== this.request) return;
        if (response.status === 404 && body.code === 'not_found') {
          void this.lookupDictionary(text, request);
          return;
        }
        this.error.set(body.message || 'Không thể dịch. Hãy thử lại.');
        this.loading.set(false);
        return;
      }
      const metadata: Metadata = JSON.parse(response.headers.get('X-VSL-Metadata') || 'null');
      const blob = await response.blob();
      if (request !== this.request) return;
      const name = metadata.labels.map(label => label.replaceAll('_', ' ')).join(' → ');
      this.show(blob, name, metadata);
    } catch {
      if (request !== this.request) return;
      this.loading.set(false);
      this.error.set('Không thể kết nối máy chủ cục bộ. Hãy kiểm tra dịch vụ rồi thử lại.');
    } finally {
      clearTimeout(timeout);
    }
  }

  private post(path: string, text: string, request: AbortController) {
    return fetch(path, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({text}), signal: request.signal,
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
          !entries.every(entry => /^(?:D[0-9]{4,5}|W[0-9]{5,6})B?$/.test(entry.id))) {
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
    if (file) this.open(file);
  }

  ngOnDestroy() {
    this.clearPreview();
  }
}

defineCustomElements();
void bootstrapApplication(TranslateComponent);
