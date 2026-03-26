# Gunakan slim-bullseye agar lebih stabil (atau tetap slim jika ingin versi terbaru)
FROM python:3.10-slim

# Instalasi Chromium dan dependencies-nya (Lebih stabil untuk OKD)
RUN apt-get update && apt-get install -y \
    wget \
    unzip \
    curl \
    xvfb \
    chromium \
    chromium-driver \
    libxi6 \
    libnss3 \
    libxss1 \
    libasound2 \
    fonts-liberation \
    libatk-bridge2.0-0 \
    libgtk-3-0 \
    libgbm1 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Set Environment Variable agar Selenium tahu lokasi Chromium
ENV CHROME_BIN=/usr/bin/chromium
ENV CHROMEDRIVER_BIN=/usr/bin/chromedriver

WORKDIR /code

# Sisanya tetap sama...
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

RUN mkdir -p /code/model_ocr /code/sessions && chmod -R 777 /code

ENV HOME=/code
ENV EASYOCR_MODULE_PATH=/code/model_ocr
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]