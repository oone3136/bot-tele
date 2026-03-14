FROM python:3.10-slim

# Set working directory
WORKDIR /code

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# BUAT FOLDER SESSIONS DI SINI
RUN mkdir -p /code/sessions && chmod 777 /code/sessions

# Copy source code
COPY . .

# Jalankan uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]