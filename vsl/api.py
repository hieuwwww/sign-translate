"""Same-origin, read-only Vietnamese → Thái Nguyên preview service."""

import json
import struct
from pathlib import Path
from threading import BoundedSemaphore

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from . import assets, catalog, lexicon, pose, qipedc, video


class Translation(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    text: str = Field(min_length=1, max_length=500)


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({'code': code, 'message': message}, status_code=status,
                        headers={'Cache-Control': 'no-store'})


def create_app(root: Path = Path('.vsl')) -> FastAPI:
    # Automatic redirects behind nginx would send clients to the Docker hostname.
    app = FastAPI(openapi_url=None, redirect_slashes=False)
    try:
        rows = catalog.isolated(root, assets.sentences(root), None)
    except (OSError, ValueError):
        rows = []
    try:
        entries = qipedc.load(root)
    except (OSError, ValueError):
        entries = None
    index = lexicon.load(root)
    total = len(lexicon.keys())
    # Bound simultaneous allocations of full MediaPipe tensors per API process.
    workers = BoundedSemaphore(2)

    @app.get('/api/health')
    @app.get('/api/health/')
    def health():
        status = 'ready' if len(index) == total else 'partial'
        if not rows or not index:
            status = 'unavailable'
        return {'status': status, 'usable': len(index), 'total': total}

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, exc: RequestValidationError):
        return error(422, 'invalid_text', 'Hãy nhập một từ hoặc câu tiếng Việt, tối đa 500 ký tự.')

    @app.post('/api/dictionary')
    @app.post('/api/dictionary/')
    def dictionary(body: Translation) -> Response:
        if not body.text.strip():
            return error(422, 'invalid_text', 'Hãy nhập một từ hoặc câu tiếng Việt.')
        if entries is None:
            return error(503, 'unavailable', 'Không tra được QIPEDC. Hãy chạy prepare-qipedc và khởi động lại API.')
        matches = entries.get(qipedc.key(body.text), [])
        return JSONResponse({'source': 'QIPEDC', 'entries': matches}, headers={'Cache-Control': 'no-store'})

    @app.post('/api/translate')
    @app.post('/api/translate/')
    def translate(body: Translation) -> Response:
        if not body.text.strip():
            return error(422, 'invalid_text', 'Hãy nhập một từ hoặc câu tiếng Việt.')
        if not rows:
            return error(503, 'unavailable', 'Thiếu dữ liệu câu tiếng Việt. Hãy chuẩn bị lại bộ dữ liệu.')

        match = catalog.resolve(rows, body.text)
        status = match['status']
        if status == 'not_found':
            return error(404, status, 'Chưa có mẫu cho nội dung này. Hãy thử một câu mẫu hoặc một từ.')
        if status == 'blocked':
            return error(409, status, 'Mẫu này đang chờ kiểm tra lại nghĩa. Hãy thử câu khác.')
        if status == 'ambiguous':
            return error(409, status, 'Câu này có nhiều cách ký cần đối chiếu. Hãy thử câu khác.')

        signer = match['signer']
        with workers:
            items = []
            for label in match['labels']:
                try:
                    # The stitcher mutates poses. Re-read even repeated signs in one sentence.
                    items.append(lexicon.read(root, signer, label, index[signer, label]))
                except (KeyError, OSError, ValueError):
                    return error(503, 'unavailable',
                                 f'Thiếu hoặc lỗi dữ liệu {label} ({signer}). Hãy tạo lại từ điển pose.')
            try:
                payload, frames, fps = pose.binary(items)
            except (ValueError, IndexError, ArithmeticError, struct.error):
                return error(503, 'unavailable', 'Không thể ghép đủ các ký hiệu. Hãy kiểm tra lại dữ liệu.')

        metadata = {k: match[k] for k in ('status', 'kind', 'region', 'ids', 'signer', 'labels')}
        metadata.update(frames=frames, fps=fps, attribution=video.VISIGN_CREDIT)
        return Response(payload, media_type='application/pose', headers={
            'X-VSL-Metadata': json.dumps(metadata, ensure_ascii=True, allow_nan=False),
            'Cache-Control': 'no-store',
        })

    return app
