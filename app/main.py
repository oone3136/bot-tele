import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
import logging
from pydantic import BaseModel

from .processor import sapaan_cerdas, ekstrak_registrasi
from .routes import telegram 

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("JasindoService")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(" [PYTHON] Memulai koneksi Bot Jasindo...")
    try:
        if not telegram.bot_client.is_connected():
            await telegram.bot_client.connect()
        
        await telegram.bot_client.start(bot_token=telegram.BOT_TOKEN)
        
        logger.info(" 🤖 Bot Jasindo Online (Fresh Session)!")
        
        app.state.tg_bot_task = asyncio.create_task(
            telegram.bot_client.run_until_disconnected()
        )
        
    except Exception as e:
        logger.error(f" [PYTHON] Gagal menyalakan layanan Bot: {e}")
    
    yield  
    
    logger.info(" [CLEANUP] Menutup Bot dan Task...")

    if hasattr(app.state, 'tg_bot_task'):
        app.state.tg_bot_task.cancel()
        try:
            await asyncio.wait_for(app.state.tg_bot_task, timeout=2.0)
        except: pass

    if telegram.bot_client.is_connected():
        await telegram.bot_client.disconnect()
            
    logger.info(" [CLEANUP] Semua proses Python dibersihkan.")

app = FastAPI(title="Unified AI Service Jasindo", lifespan=lifespan)

class UserInput(BaseModel):
    text: str

app.include_router(telegram.router) 


@app.get("/")
def read_root():
    return {
        "status": "Python Service is Running", 
        "docs": "/docs",
        "service": "Jasindo Unified AI"
    }

@app.post("/api/v1/say-hello", tags=["AI Logic"])
async def api_say_hello(user_input: UserInput, nama_user: str = "User"):
    pesan, kategori = await sapaan_cerdas(user_input.text, nama_user)
    return {
    "reply": pesan,
    "kategori": kategori
}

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