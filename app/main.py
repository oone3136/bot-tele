import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel

from .processor import sapaan_cerdas, ekstrak_registrasi
from .routes import telegram 
from . import ocr

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 [PYTHON] Starting Telegram Services (Bot & User Account)...")
    try:
        await telegram.start_telegram_clients()
        print("✅ [PYTHON] All Telegram Clients are Online!")
    except Exception as e:
        print(f"❌ [PYTHON] Gagal menyalakan layanan Telegram: {e}")
    
    yield  
    
    print("[PYTHON] Disconnecting Telegram Clients...")
    if telegram.bot_client.is_connected():
        await telegram.bot_client.disconnect()
    if telegram.user_client.is_connected():
        await telegram.user_client.disconnect()

app = FastAPI(title="Unified AI Service Jasindo", lifespan=lifespan)

class UserInput(BaseModel):
    text: str

app.include_router(ocr.router, prefix="/api/v1/ocr", tags=["OCR"])
app.include_router(telegram.router) 


@app.get("/")
def read_root():
    return {
        "status": "Python Service is Running", 
        "docs": "/docs",
        "service": "Jasindo Unified AI"
    }

@app.post("/api/v1/say-hello", tags=["AI Logic"])
async def api_say_hello(user_input: UserInput):
    hasil = sapaan_cerdas(user_input.text)
    return {"reply": hasil}

@app.post("/api/v1/register", tags=["AI Logic"])
async def api_register(user_input: UserInput):
    data = ekstrak_registrasi(user_input.text)
    
    if data.get("is_intent_only"):
        return {
            "status": "need_data",
            "message": "Silakan lengkapi form pendaftaran:\n\nusername: \nnama lengkap: \ncabang: "
        }

    missing = []
    if not data.get("username"): missing.append("username")
    if not data.get("nama"): missing.append("nama lengkap")
    if not data.get("kota"): missing.append("cabang")
    
    if missing:
        return {
            "status": "false",
            "message": f"Data belum lengkap. Mohon isi bagian: {', '.join(missing)}",
            "partial_data": {
                "username": data.get("username"),
                "nama": data.get("nama"),
                "cabang": data.get("kota")
            }
        }
        
    return {
        "status": "success",
        "message": "Data registrasi berhasil diekstrak.",
        "extracted_data": {
            "username": data["username"],
            "nama": data["nama"],
            "cabang": data["kota"] 
        }
    }