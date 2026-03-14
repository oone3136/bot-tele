# app/main.py
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel

# Import internal
from .processor import sapaan_cerdas, ekstrak_registrasi
from .routes import telegram

# 1. Definisi Lifespan (Manajemen Startup & Shutdown)
@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup Logic ---
    print("[PYTHON] Starting Telethon...")
    await telegram.client.connect()
    
    # Menjalankan listener di background agar tidak memblock server
    asyncio.create_task(telegram.client.run_until_disconnected())
    print("[PYTHON] Telethon Connected & Listener Active.")
    
    yield  # Di sini aplikasi FastAPI berjalan
    
    # --- Shutdown Logic ---
    print("[PYTHON] Disconnecting Telethon...")
    await telegram.client.disconnect()

# 2. Inisialisasi App (Hanya sekali panggil FastAPI())
app = FastAPI(title="Unified AI Service", lifespan=lifespan)

# 3. Model Data
class UserInput(BaseModel):
    text: str

# 4. Daftarkan Router (Dari file terpisah)
app.include_router(telegram.router)

# 5. Endpoints Utama
@app.get("/")
def read_root():
    return {"status": "Python Service is Running", "docs": "/docs"}

@app.post("/api/v1/say-hello", tags=["AI Logic"])
async def api_say_hello(user_input: UserInput):
    hasil = sapaan_cerdas(user_input.text)
    return {"reply": hasil}

@app.post("/api/v1/register", tags=["AI Logic"])
async def api_register(user_input: UserInput):
    data = ekstrak_registrasi(user_input.text)
    
    if not data.get("username") or not data.get("nama"):
        return {"status": "failed", "message": "Format tidak lengkap"}
        
    return {
        "status": "success",
        "extracted_data": data
    }