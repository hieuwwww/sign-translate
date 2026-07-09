# Docker Deployment

Chạy toàn bộ stack bằng một lệnh:

```bash
docker compose up --build
```

## Services

| Service | URL | Mô tả |
|---------|-----|-------|
| **frontend** | http://localhost:8080 | Angular app (nginx reverse proxy) |
| **translation** | http://localhost:5000 | Flask API — spoken → signed pose |
| **vncorenlp** | http://localhost:8000 | FastAPI — phân tích câu tiếng Việt |

Frontend proxy qua nginx:
- `/api/nlp/*` → vncorenlp
- `/api/translation/*` → translation

## VnCoreNLP API

```bash
# Health check
curl http://localhost:8000/health

# Phân tích câu → signed_language
curl -X POST http://localhost:8000/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{"text": "con mèo"}'

# Gloss cho một label
curl -X POST http://localhost:8000/api/v1/gloss-string \
  -H "Content-Type: application/json" \
  -d '{"label": "con mèo"}'
```

## Build lexicon (convert_vsl_to_lexicon.py)

Chạy khi vncorenlp service đang hoạt động:

```bash
# Docker network
docker compose up -d vncorenlp

# Từ host (vncorenlp exposed port 8000)
cd spoken-to-signed-translation/assets/vsl_lexicon
set VNCORENLP_API_URL=http://localhost:8000
python convert_vsl_to_lexicon.py ^
  --labels-file labels.csv ^
  --pose-dir haf ^
  --output-dir .
```

## Dev local (không Docker)

```bash
# Terminal 1 — VnCoreNLP
cd spoken-to-signed-translation/assets/vsl_lexicon/VnCoreNLP
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000

# Terminal 2 — Translation API
cd spoken-to-signed-translation
pip install -e . flask flask-cors
python app.py

# Terminal 3 — Frontend
cd translate
npm start
```
