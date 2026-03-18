# Gunakan slim-bullseye agar lebih stabil untuk library C++ (OpenCV/EasyOCR)
FROM python:3.10-slim

# 1. INSTALL DEPENDENCY OS (PENTING UNTUK OPENCV & OCR)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Set working directory ke /code
WORKDIR /code

# 2. OPTIMASI PIP & INSTALL DEPENDENCIES
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 3. FIX PERMISSION ERROR (Agar EasyOCR tidak menulis ke root '/')
# Kita buat folder di dalam /code dan beri akses penuh (chmod 777)
RUN mkdir -p /code/model_ocr && chmod 777 /code/model_ocr
RUN mkdir -p /code/sessions && chmod 777 /code/sessions

# Set Environment Variable agar library tahu folder kerjanya
ENV HOME=/code
ENV EASYOCR_MODULE_PATH=/code/model_ocr
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# 4. COPY SOURCE CODE
COPY . .

# Pastikan user docker bisa menulis ke folder sessions & model
RUN chmod -R 777 /code/sessions /code/model_ocr

# 5. JALANKAN UVICORN (Gunakan 1 worker agar Telethon Session tidak bentrok)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1"]