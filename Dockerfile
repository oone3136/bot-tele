# Gunakan slim-bullseye agar lebih stabil untuk library C++ (OpenCV/EasyOCR)
FROM python:3.10-slim


RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /code

COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

RUN mkdir -p /code/model_ocr && chmod 777 /code/model_ocr
RUN mkdir -p /code/sessions && chmod 777 /code/sessions

ENV HOME=/code
ENV EASYOCR_MODULE_PATH=/code/model_ocr
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
ENV MALLOC_TRIM_THRESHOLD_=100000

COPY . .

RUN chmod -R 777 /code/sessions /code/model_ocr

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1", "--limit-concurrency", "10"]