import {Component, ElementRef, OnDestroy, signal, viewChild} from '@angular/core';
import {facePaths} from './contours';

interface Landmark { x: number; y: number; visibility?: number }
interface Detection {
  capturedAt: number;
  pose?: Landmark[];
  face?: Landmark[];
  left?: Landmark[];
  right?: Landmark[];
  failed?: boolean;
}
interface Suggestion {
  word: string;
  id: string;
  source: 'ViSign' | 'QIPEDC';
  region: string | null;
  video_id: string;
}
interface Sentence {
  text: string;
  labels: string[];
  method: 'sequence' | 'direction';
  source: 'ViSign' | 'QIPEDC';
  references: string[];
}

interface Draft { fsw: string; times: number[] }

// FSW spatial symbols use the upper-left corner as their origin. The Sutton
// line and fill fonts share that origin, with separate private-use ranges.
function writing(draft: Draft) {
  const boxes = draft.fsw.split(' ').map((box, i) => {
    const marks = Array.from(box.matchAll(/S([0-9a-f]{3})([0-5][0-9a-f])(\d{3})x(\d{3})/g),
      ([, base, variant, x, y]) => {
        const index = (parseInt(base, 16) - 0x100) * 96 + parseInt(variant, 16) + 1;
        return {x: Number(x), y: Number(y), line: String.fromCodePoint(0xf0000 + index),
          fill: String.fromCodePoint(0x100000 + index)};
      });
    const xs = marks.map(mark => mark.x), ys = marks.map(mark => mark.y);
    const left = Math.min(...xs) - 4, top = Math.min(...ys) - 4;
    const view = `${left} ${top} ${Math.max(...xs) + 42 - left} ${Math.max(...ys) + 42 - top}`;
    return {marks, view, time: draft.times[i].toFixed(2).replace('.', ',')};
  });
  return {boxes, fsw: draft.fsw};
}

const handPaths = [[0, 1, 2, 3, 4], [0, 5, 6, 7, 8], [5, 9, 10, 11, 12], [9, 13, 14, 15, 16], [13, 17, 18, 19, 20], [17, 0]];
const modelError = 'Không chạy được mô hình nhận diện. Hãy kiểm tra WebGL và thử lại trên trình duyệt mới.';
const fileError = 'Không đọc được video. Hãy chọn tệp có hình ảnh mà trình duyệt phát được, như MP4 (H.264) hoặc WebM (VP8/VP9).';

function draw(ctx: CanvasRenderingContext2D, marks: Landmark[] | undefined, paths: number[][], color: string) {
  if (!marks?.length) return;
  ctx.strokeStyle = color;
  ctx.beginPath();
  for (const path of paths) {
    let connected = false;
    for (const i of path) {
      const point = marks[i];
      if (!point || (point.visibility ?? 1) < .4) {
        connected = false;
        continue;
      }
      const x = point.x * ctx.canvas.width, y = point.y * ctx.canvas.height;
      if (connected) ctx.lineTo(x, y);
      else ctx.moveTo(x, y);
      connected = true;
    }
  }
  ctx.stroke();
}

@Component({
  selector: 'app-camera',
  templateUrl: './camera.html',
  host: {'(window:pagehide)': 'stop()'},
})
export class CameraComponent implements OnDestroy {
  readonly video = viewChild.required<ElementRef<HTMLVideoElement>>('feed');
  readonly overlay = viewChild.required<ElementRef<HTMLCanvasElement>>('overlay');
  readonly phase = signal<'off' | 'permission' | 'loading' | 'ready' | 'signing' | 'reading' | 'searching' | 'replay'>('off');
  readonly sentence = signal(false);
  readonly fileName = signal('');
  readonly progress = signal(0);
  readonly sentences = signal<Sentence[]>([]);
  readonly draft = signal<ReturnType<typeof writing> | null>(null);
  readonly tracking = signal('');
  readonly error = signal('');
  readonly suggestions = signal<Suggestion[]>([]);
  readonly sample = signal<Suggestion | null>(null);
  readonly chosen = signal('');
  private session?: AbortController;
  private stream?: MediaStream;
  private objectUrl?: string;
  private worker?: Worker;
  private animation = 0;
  private deadline?: ReturnType<typeof setTimeout>;
  private watchdog?: ReturnType<typeof setTimeout>;
  private started = 0;
  private frames: number[][][] = [];
  private times: number[] = [];

  get limit() { return this.sentence() ? 16 : 8; }

  setMode(sentence: boolean) {
    if (this.phase() !== 'off' && this.phase() !== 'ready') return;
    this.dismiss();
    this.chosen.set('');
    this.error.set('');
    this.sentence.set(sentence);
  }

  openFile(file: File) {
    if (this.session) return;
    if (file.size > 100 * 1024 * 1024) return this.stop('Tệp quá lớn. Hãy chọn video tối đa 100 MiB.');
    this.error.set('');
    this.fileName.set(file.name);
    this.phase.set('reading');
    this.progress.set(0);
    const session = this.session = new AbortController();
    const {signal} = session;
    const video = this.video().nativeElement;
    this.watchdog = setTimeout(() => this.stop(fileError), 15000);
    const checkDuration = () => {
      const {duration} = video;
      if (duration > this.limit || duration < (this.sentence() ? .5 : .3)) {
        return this.stop(`Hãy chọn video dài từ ${this.sentence() ? '0,5' : '0,3'} đến ${this.limit} giây.`);
      }
      if (!Number.isFinite(duration)) return this.stop(fileError);
      this.readFrames(video, signal);
    };
    try {
      // File extensions and container headers don't establish codec support.
      video.addEventListener('error', () => this.stop(fileError), {signal});
      video.addEventListener('loadeddata', () => {
        if (!video.videoWidth || !video.videoHeight) return this.stop(fileError);
        if (video.duration !== Infinity) return checkDuration();
        // Some WebM recorders omit duration. Seeking just past the allowed
        // interval finds EOF for short files without scanning a long recording.
        video.addEventListener('seeked', checkDuration, {once: true, signal});
        video.currentTime = this.limit + 1;
      }, {once: true, signal});
      video.src = this.objectUrl = URL.createObjectURL(file);
    } catch {
      if (!signal.aborted) this.stop(fileError);
    }
  }

  private readFrames(video: HTMLVideoElement, signal: AbortSignal) {
    // Seek only after the previous inference completes. A slow device takes
    // longer to finish but sees the same video timestamps and never queues frames.
    // Fragmented video can revise the duration as we seek. Keep one clock.
    const duration = video.duration;
    const count = Math.ceil(duration * 15);
    let position = 0;
    const advance = () => {
      clearTimeout(this.watchdog);
      this.progress.set(Math.round(100 * position / count));
      if (position === count) {
        this.worker?.terminate();
        this.worker = undefined;
        video.currentTime = 0;
        void this.finish();
        return;
      }
      this.watchdog = setTimeout(() => this.stop(fileError), 15000);
      const time = (position + .5) * duration / count;
      video.addEventListener('seeked', async () => {
        try {
          const bitmap = await createImageBitmap(video, {resizeWidth: Math.min(640, video.videoWidth)});
          if (signal.aborted) return bitmap.close();
          clearTimeout(this.watchdog);
          this.watchdog = setTimeout(() => this.stop(modelError), 40000);
          this.worker!.postMessage({bitmap, time: time * 1000}, [bitmap]);
        } catch {
          if (!signal.aborted) this.stop(fileError);
        }
      }, {once: true, signal});
      video.currentTime = time;
    };
    this.started = 0;
    try {
      const worker = this.worker = new Worker('assets/holistic/worker.js');
      worker.onerror = () => { if (!signal.aborted) this.stop(modelError); };
      worker.onmessage = ({data}: MessageEvent<Detection>) => {
        if (worker !== this.worker) return;
        if (data.failed) return this.stop(modelError);
        this.render(data);
        position++;
        advance();
      };
      advance();
    } catch { this.stop(modelError); }
  }

  async start() {
    if (this.session) return;
    if (!navigator.mediaDevices?.getUserMedia || !window.isSecureContext) {
      this.error.set('Camera cần trình duyệt hỗ trợ và địa chỉ HTTPS hoặc 127.0.0.1.');
      return;
    }
    this.error.set('');
    const session = this.session = new AbortController();
    this.phase.set('permission');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({video: true, audio: false});
      if (session.signal.aborted) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      this.stream = stream;
      stream.getVideoTracks()[0].addEventListener('ended', () => this.stop('Đã mất kết nối camera. Hãy bật lại.'), {signal: session.signal});
      const video = this.video().nativeElement;
      this.phase.set('loading');
      this.watchdog = setTimeout(() => this.stop(modelError), 40000);
      video.srcObject = stream;
      await video.play();
      if (session.signal.aborted) return;
      const worker = this.worker = new Worker('assets/holistic/worker.js');
      worker.onerror = () => { if (worker === this.worker) this.stop(modelError); };
      worker.onmessage = ({data}: MessageEvent<Detection>) => {
        if (worker !== this.worker) return;
        if (data.failed) return this.stop(modelError);
        clearTimeout(this.watchdog);
        this.render(data);
        this.nextFrame(worker, video, data.capturedAt);
      };
      this.nextFrame(worker, video, -Infinity);
    } catch (error) {
      if (session.signal.aborted) return;
      if (this.stream) return this.stop(modelError);
      const name = error instanceof DOMException ? error.name : '';
      this.stop(name === 'NotAllowedError' ? 'Chưa có quyền dùng camera. Hãy cho phép trong cài đặt trình duyệt rồi thử lại.'
        : name === 'NotFoundError' ? 'Không tìm thấy camera. Hãy kết nối thiết bị rồi thử lại.'
        : 'Không mở được camera. Hãy kiểm tra xem ứng dụng khác có đang sử dụng camera không.');
    }
  }

  private nextFrame(worker: Worker, video: HTMLVideoElement, last: number) {
    this.animation = requestAnimationFrame(async () => {
      const time = performance.now();
      if (worker !== this.worker) return;
      if (time - last < 45 || video.readyState < video.HAVE_CURRENT_DATA) return this.nextFrame(worker, video, last);
      try {
        const width = Math.min(640, video.videoWidth);
        const bitmap = await createImageBitmap(video, {resizeWidth: width});
        if (worker !== this.worker) return bitmap.close();
        worker.postMessage({bitmap, time}, [bitmap]);
      } catch {
        if (worker === this.worker) this.stop(modelError);
      }
    });
  }

  private render(detection: Detection) {
    const {pose, left, right, face, capturedAt} = detection;
    const video = this.video().nativeElement, canvas = this.overlay().nativeElement;
    if (canvas.width !== video.videoWidth || canvas.height !== video.videoHeight) {
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
    }
    const ctx = canvas.getContext('2d')!;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.lineWidth = Math.max(1.5, canvas.width / 340);
    draw(ctx, pose, [[15, 13, 11, 12, 14, 16], [11, 23], [12, 24]], '#75f4fc');
    draw(ctx, left, handPaths, '#fff45a');
    draw(ctx, right, handPaths, '#fff45a');
    ctx.lineWidth *= .65;
    draw(ctx, face, facePaths, '#ffffff');
    this.tracking.set(!pose || [11, 12].some(i => (pose[i]?.visibility ?? 0) < .4) ? 'Hãy để cả hai vai trong hình.'
      : !left?.length && !right?.length ? 'Hãy đưa tay vào khung hình.'
      : !face?.length ? 'Đã thấy tay. Hãy nhìn về phía camera.' : 'Đã thấy vai, mặt và bàn tay.');
    if (this.phase() === 'loading') this.phase.set('ready');
    if ((this.phase() !== 'signing' && this.phase() !== 'reading') || capturedAt < this.started ||
        this.times.length >= (this.sentence() ? 360 : 180)) return;
    const point = (p?: Landmark) => p ? [p.x * canvas.width, p.y * canvas.height, p.visibility ?? 1] : [0, 0, 0];
    const hand = (points?: Landmark[]) => Array.from({length: 21}, (_, i) => point(points?.[i]));
    this.frames.push([point(pose?.[11]), point(pose?.[12]), ...hand(left), ...hand(right)]);
    this.times.push((capturedAt - this.started) / 1000);
  }

  begin() {
    if (this.phase() !== 'ready') return;
    this.dismiss();
    this.chosen.set('');
    this.error.set('');
    this.phase.set('signing');
    this.started = performance.now();
    this.deadline = setTimeout(() => {
      this.clearSegment();
      this.phase.set('ready');
      this.error.set(`Đã quá ${this.limit} giây. Hãy ký ngắn hơn rồi bấm Kết thúc.`);
    }, this.limit * 1000);
  }

  async finish() {
    if ((this.phase() !== 'signing' && this.phase() !== 'reading') || !this.session) return;
    const {signal} = this.session;
    const body = JSON.stringify({frames: this.frames, times: this.times});
    const sentence = this.sentence();
    const next = this.fileName() ? 'replay' : 'ready';
    const short = this.times.length < (sentence ? 8 : 5);
    this.clearSegment();
    if (short) {
      this.phase.set(next);
      this.error.set('Chưa có đủ khung hình. Hãy ký chậm hơn rồi bấm Kết thúc.');
      return;
    }
    this.phase.set('searching');
    try {
      const response = await fetch(sentence ? '/api/sentence' : '/api/suggest', {method: 'POST', headers: {'Content-Type': 'application/json'},
        body, signal: AbortSignal.any([signal, AbortSignal.timeout(15000)])});
      const result = await response.json();
      if (signal.aborted) return;
      if (response.ok && result.signwriting?.fsw) this.draft.set(writing(result.signwriting));
      if (!response.ok) this.error.set(result.message || 'Không so được mẫu. Hãy thử lại.');
      else if (!result.suggestions.length) this.error.set(sentence
        ? 'Chưa nhận ra câu trong kho mẫu. Hãy thử một câu ngắn hơn hoặc tra từng từ.'
        : 'Chưa có mẫu đủ gần. Hãy thử ký lại một từ.');
      else if (sentence) this.sentences.set(result.suggestions);
      else this.suggestions.set(result.suggestions);
    } catch {
      if (!signal.aborted) this.error.set('Không kết nối được máy chủ cục bộ. Hãy thử lại.');
    } finally {
      if (!signal.aborted) this.phase.set(next);
    }
  }

  dismiss() {
    this.draft.set(null);
    this.sample.set(null);
    this.suggestions.set([]);
    this.sentences.set([]);
  }

  private clearSegment() {
    clearTimeout(this.deadline);
    this.frames = [];
    this.times = [];
  }

  stop(message = '') {
    this.session?.abort();
    this.session = undefined;
    this.stream?.getTracks().forEach(track => track.stop());
    this.stream = undefined;
    cancelAnimationFrame(this.animation);
    clearTimeout(this.watchdog);
    this.worker?.terminate();
    this.worker = undefined;
    const video = this.video().nativeElement;
    video.srcObject = null;
    if (this.objectUrl) {
      video.pause();
      video.removeAttribute('src');
      video.load();
      URL.revokeObjectURL(this.objectUrl);
      this.objectUrl = undefined;
    }
    this.fileName.set('');
    this.overlay().nativeElement.width = 0;
    this.clearSegment();
    this.dismiss();
    this.chosen.set('');
    this.tracking.set('');
    this.phase.set('off');
    this.error.set(message);
  }

  ngOnDestroy() { this.stop(); }
}
