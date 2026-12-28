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

const handPaths = [[0, 1, 2, 3, 4], [0, 5, 6, 7, 8], [5, 9, 10, 11, 12], [9, 13, 14, 15, 16], [13, 17, 18, 19, 20], [17, 0]];
const modelError = 'Không chạy được mô hình nhận diện. Hãy kiểm tra WebGL và thử lại trên trình duyệt mới.';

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
  readonly phase = signal<'off' | 'permission' | 'loading' | 'ready' | 'signing' | 'searching'>('off');
  readonly tracking = signal('');
  readonly error = signal('');
  readonly suggestions = signal<Suggestion[]>([]);
  readonly sample = signal<Suggestion | null>(null);
  readonly chosen = signal('');
  private session?: AbortController;
  private stream?: MediaStream;
  private worker?: Worker;
  private animation = 0;
  private deadline?: ReturnType<typeof setTimeout>;
  private watchdog?: ReturnType<typeof setTimeout>;
  private started = 0;
  private frames: number[][][] = [];
  private times: number[] = [];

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
    if (this.phase() !== 'signing' || capturedAt < this.started || this.times.length >= 180) return;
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
      this.error.set('Đã quá 8 giây. Hãy ký một từ rồi bấm Kết thúc.');
    }, 8000);
  }

  async finish() {
    if (this.phase() !== 'signing' || !this.session) return;
    const {signal} = this.session;
    const body = JSON.stringify({frames: this.frames, times: this.times});
    const short = this.times.length < 5;
    this.clearSegment();
    if (short) {
      this.phase.set('ready');
      this.error.set('Chưa có đủ khung hình. Hãy ký chậm hơn rồi bấm Kết thúc.');
      return;
    }
    this.phase.set('searching');
    try {
      const response = await fetch('/api/suggest', {method: 'POST', headers: {'Content-Type': 'application/json'},
        body, signal: AbortSignal.any([signal, AbortSignal.timeout(15000)])});
      const result = await response.json();
      if (signal.aborted) return;
      if (!response.ok) this.error.set(result.message || 'Không so được mẫu. Hãy thử lại.');
      else if (!result.suggestions.length) this.error.set('Chưa có mẫu đủ gần. Hãy thử ký lại một từ.');
      else this.suggestions.set(result.suggestions);
    } catch {
      if (!signal.aborted) this.error.set('Không kết nối được máy chủ cục bộ. Hãy thử lại.');
    } finally {
      if (!signal.aborted) this.phase.set('ready');
    }
  }

  dismiss() {
    this.sample.set(null);
    this.suggestions.set([]);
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
    this.video().nativeElement.srcObject = null;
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
