FROM node:24-bookworm-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim-bookworm
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/srv/backend \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MALLOC_ARENA_MAX=2 \
    DATA_DIR=/data DATABASE_URL=sqlite:////data/documind.db SECURE_COOKIE=true \
    EMBEDDING_MODEL=compact MAX_PAGES=15 MAX_BYTES=5000000 \
    TESSDATA_PREFIX=/usr/share/tesseract-ocr/5/tessdata
RUN apt-get update && apt-get install -y --no-install-recommends gosu curl ca-certificates tesseract-ocr-eng libgomp1 libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt ./
RUN sed '/^pandas$/d;/^matplotlib$/d' requirements.txt > hosted.txt && pip install --no-cache-dir -r hosted.txt onnxruntime==1.32.0 tokenizers==0.23.3
ARG MODEL=https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41
RUN mkdir encoder && cd encoder && \
    curl -fsSL --retry 3 "$MODEL/onnx/model_quint8_avx2.onnx" -o model.onnx && \
    curl -fsSL --retry 3 "$MODEL/tokenizer.json" -o tokenizer.json && \
    echo "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21  model.onnx" | sha256sum -c - && \
    echo "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037  tokenizer.json" | sha256sum -c -
COPY backend backend
COPY ml/models ml/models
COPY --from=web /web/dist frontend/dist
COPY scripts/hosted.sh scripts/admin.py scripts/
RUN useradd -m -u 10001 app && chmod +x scripts/hosted.sh
CMD ["/srv/scripts/hosted.sh"]
