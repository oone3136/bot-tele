# Gunakan slim-buster atau slim-bullseye agar lebih stabil untuk library C++
FROM python:3.10-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /code

COPY requirements.txt .

RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

RUN mkdir -p /root/.EasyOCR/model && chmod 777 /root/.EasyOCR/model

RUN mkdir -p /code/sessions && chmod 777 /code/sessions

COPY . .

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]