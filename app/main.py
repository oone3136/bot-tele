import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
import logging
from pydantic import BaseModel

from .processor import sapaan_cerdas, ekstrak_registrasi
from .routes import telegram 
from . import ocr

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("JasindoService")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 [PYTHON] Starting Telegram Services...")
    try:
        await telegram.start_telegram_clients()
        app.state.tg_bot_task = asyncio.create_task(
            telegram.bot_client.run_until_disconnected()
        )
        if await telegram.user_client.is_user_authorized():
            app.state.tg_user_task = asyncio.create_task(
                telegram.user_client.run_until_disconnected()
            )
            logger.info("✅ [PYTHON] User Client Task started.")
        else:
            app.state.tg_user_task = None
            logger.warning("⚠️ [PYTHON] User Client standby (belum login). Task tidak dijalankan.")
        
        logger.info("✅ [PYTHON] Telegram Service Initialization complete!")
        
    except Exception as e:
        logger.error(f"❌ [PYTHON] Gagal menyalakan layanan Telegram: {e}")
    
    yield  
    
    logger.info("[PYTHON] Disconnecting Telegram Clients...")
    
    if hasattr(app.state, 'tg_bot_task') and app.state.tg_bot_task:
        app.state.tg_bot_task.cancel()
    if hasattr(app.state, 'tg_user_task') and app.state.tg_user_task:
        app.state.tg_user_task.cancel()

    try:
        if telegram.bot_client.is_connected():
            await telegram.bot_client.disconnect()
        if telegram.user_client.is_connected():
            await telegram.user_client.disconnect()
    except Exception as e:
        logger.error(f"Error during disconnect: {e}")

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