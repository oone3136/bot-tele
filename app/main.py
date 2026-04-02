# app/main.py
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel

from .processor import sapaan_cerdas, ekstrak_registrasi
from .routes import telegram
from . import ocr


@asynccontextmanager
async def lifespan(app: FastAPI):

    print("[PYTHON] Starting Telethon...")
    await telegram.client.connect()
    
    asyncio.create_task(telegram.client.run_until_disconnected())
    print("[PYTHON] Telethon Connected & Listener Active.")
    
    yield  
    print("[PYTHON] Disconnecting Telethon...")
    await telegram.client.disconnect()

app = FastAPI(title="Unified AI Service", lifespan=lifespan)

class UserInput(BaseModel):
    text: str

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[PYTHON] Starting Telethon via MTProto...")
    try:
        await telegram.client.start(bot_token=telegram.BOT_TOKEN)
        
        asyncio.create_task(telegram.client.run_until_disconnected())
        print("🚀 [PYTHON] Jasindo Bot Ready & Listening!")
    except Exception as e:
        print(f"❌ [PYTHON] Gagal menyalakan bot: {e}")
    
    yield  
    
    print("[PYTHON] Disconnecting Telethon...")
    await telegram.client.disconnect()

app = FastAPI(title="Unified AI Service", lifespan=lifespan)

app.include_router(ocr.router, prefix="/api/v1/ocr", tags=["OCR"])

app.include_router(telegram.router)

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
    
    if data.get("is_intent_only"):
        return {
            "status": "need_data",
            "message": "Silakan lengkapi form pendaftaran:\n\nusername: \nnama lengkap: \ncabang: "
        }
    
    if not data.get("username") or not data.get("nama") or not data.get("kota"):
        missing = []
        if not data.get("username"): missing.append("username")
        if not data.get("nama"): missing.append("nama lengkap")
        if not data.get("kota"): missing.append("cabang")
        
        return {
            "status": "false",
            "message": f"Data belum lengkap. Mohon isi bagian: {', '.join(missing)}",
            "partial_data": data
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
