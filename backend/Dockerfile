FROM python:3.11-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/srv/backend HF_HOME=/srv/cache TESSDATA_PREFIX=/usr/share/tesseract-ocr/5/tessdata OMP_NUM_THREADS=2
WORKDIR /srv
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr-eng libgomp1 libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt backend/semantic.txt ./
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements.txt -r semantic.txt
COPY backend backend
COPY ml/models ml/models
COPY scripts/admin.py scripts/admin.py
RUN useradd --create-home --uid 10001 app && mkdir -p /srv/cache /srv/data && chown -R app:app /srv/cache /srv/data
USER app
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
