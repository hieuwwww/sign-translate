import {Component, CUSTOM_ELEMENTS_SCHEMA, ElementRef, OnDestroy, signal, viewChild} from '@angular/core';
import {bootstrapApplication} from '@angular/platform-browser';
import {defineCustomElements} from 'pose-viewer/loader';

interface Metadata {
  signer: string;
  labels: string[];
  attribution: string;
  frames: number;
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
  readonly examples = ['Mắt tôi bị đau.', 'Tôi không biết.', 'Cái nào là của bạn?', 'Bác sĩ'];
  readonly text = signal('');
  readonly preview = signal<Preview | null>(null);
  readonly loading = signal(false);
  readonly playing = signal(false);
  readonly speeds = speeds;
  readonly speed = signal(initialSpeed());
  readonly error = signal('');
  readonly invalidText = signal(false);
  readonly dragging = signal(false);
  readonly input = viewChild.required<ElementRef<HTMLTextAreaElement>>('input');
  readonly viewer = viewChild<ElementRef<HTMLPoseViewerElement>>('viewer');
  private request?: AbortController;
  private playbackTimeout?: ReturnType<typeof setTimeout>;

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
    } catch {
      if (preview === this.preview()) this.playbackError();
    }
  }

  changeSpeed(value: string): void {
    const rate = Number(value);
    if (!speeds.includes(rate)) return;
    this.speed.set(rate);
    const viewer = this.viewer()?.nativeElement;
    if (viewer) viewer.playbackRate = rate;
    try {
      localStorage.setItem(speedKey, String(rate));
    } catch { /* Keep the in-memory selection for this visit. */ }
  }

  async toggle() {
    const viewer = this.viewer()?.nativeElement;
    if (!viewer || this.loading()) return;
    if (this.playing()) await viewer.pause();
    else await viewer.play();
    if (viewer === this.viewer()?.nativeElement) this.playing.set(!viewer.paused);
  }

  private clearPreview() {
    clearTimeout(this.playbackTimeout);
    this.request?.abort();
    this.request = undefined;
    const current = this.preview();
    if (current) URL.revokeObjectURL(current.url);
    this.preview.set(null);
    this.loading.set(false);
    this.playing.set(false);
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
    const deadline = 15000;
    let timeout: ReturnType<typeof setTimeout> | undefined;
    let signal = request.signal;
    if ('any' in AbortSignal && 'timeout' in AbortSignal) {
      signal = AbortSignal.any([signal, AbortSignal.timeout(deadline)]);
    } else {
      timeout = setTimeout(() => request.abort(), deadline);
    }
    try {
      const response = await fetch('/api/translate', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({text}), signal,
      });
      if (!response.ok) {
        const body = await response.json();
        if (request !== this.request) return;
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
      if (request === this.request) this.request = undefined;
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
