# Gunakan slim-bullseye untuk stabilitas OpenCV & EasyOCR
FROM python:3.10-slim

# 1. Instalasi Dependencies Sistem & Google Chrome Resmi
RUN apt-get update && apt-get install -y \
    wget \
    gnupg \
    unzip \
    curl \
    xvfb \
    libxi6 \
    libgconf-2-4 \
    libnss3 \
    libxss1 \
    libasound2 \
    fonts-liberation \
    libappindicator3-1 \
    libatk-bridge2.0-0 \
    libgtk-3-0 \
    && wget -q -O - https://dl-ssl.google.com/linux/linux_signing_key.pub | apt-key add - \
    && echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" >> /etc/apt/sources.list.d/google.conf \
    && apt-get update \
    && apt-get install -y google-chrome-stable \
    && apt-get clean \
    remove -y wget curl unzip && rm -rf /var/lib/apt/lists/*

WORKDIR /code

# 2. Instalasi Library Python
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 3. Setup Folder untuk Model OCR & Session WhatsApp
# Penting: OKD butuh permission yang fleksibel
RUN mkdir -p /code/model_ocr /code/sessions && \
    chmod -R 777 /code/model_ocr /code/sessions

# 4. Environment Variables
ENV HOME=/code
ENV EASYOCR_MODULE_PATH=/code/model_ocr
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
# Agar Chrome bisa jalan tanpa sandbox di Container
ENV CHROME_BIN=/usr/bin/google-chrome-stable

COPY . .

# Pastikan folder bisa ditulisi oleh user random di OKD
RUN chmod -R 777 /code

# Port 8080 biasanya standar untuk OKD/OpenShift
EXPOSE 8080

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1"]