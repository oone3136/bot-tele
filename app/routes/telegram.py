from typing import List, Any, Optional, Union
import os, asyncio, httpx
from fastapi import APIRouter, HTTPException
from telethon import TelegramClient, events, Button
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/telegram", tags=["Telegram Operations"])

# --- CONFIGURATION ---
api_id = 34612827
api_hash = 'ef639f8a5b28c3dadb87c496062d308c'
BOT_TOKEN = '8600839738:AAFGnqExWQE-Kp41q44GVVmeUQVf490-QPs'

# Setup folder sessions jika belum ada
SESSION_DIR = 'sessions'
if not os.path.exists(SESSION_DIR):
    os.makedirs(SESSION_DIR)

# Webhook Configuration
APP_ENV = os.getenv('APP_ENV', 'development')
N8N_WEBHOOK = os.getenv('N8N_WEBHOOK_PROD') if APP_ENV == 'production' else os.getenv('N8N_WEBHOOK_DEV')
print(f"🚀 Running in {APP_ENV} mode. Webhook: {N8N_WEBHOOK}")

# --- CLIENT INITIALIZATION ---
# 1. Bot Client (Untuk handle /start dan tombol)
bot_client = TelegramClient(os.path.join(SESSION_DIR, 'bot_official'), api_id, api_hash)
# 2. User Client (Untuk handle chat pribadi/japri ke nomor HP)
user_client = TelegramClient(os.path.join(SESSION_DIR, 'user_account'), api_id, api_hash)

# --- MODELS ---
class LoginRequest(BaseModel):
    phone: str

class VerifyRequest(BaseModel):
    phone: str
    code: str

class ButtonItem(BaseModel):
    id: str
    text: str

class MessageContent(BaseModel):
    title: Optional[str] = ""
    text: str
    footer: Optional[str] = ""
    buttons: Optional[List[ButtonItem]] = []

class MessageRequest(BaseModel):
    chat_id: str
    message: Union[str, MessageContent, Any]

# --- HANDLERS (BOT CLIENT) ---
@bot_client.on(events.NewMessage(pattern='/start'))
async def bot_start_handler(event):
    try:
        sender = await event.get_sender()
        chat_id = event.chat_id
        sender_name = getattr(sender, 'first_name', 'User')
        
        payload = {
            'chatId': str(chat_id),
            'sender_name': sender_name,
            'username': getattr(sender, 'username', ''),
            'type': 'bot_registration', 
            'text': event.raw_text 
        }

        async with httpx.AsyncClient(verify=False) as c:
            await c.post(N8N_WEBHOOK, json=payload, timeout=10)
            
        await event.respond(
            f"Halo **{sender_name}**!\n\n"
            "Terima kasih telah mengaktifkan layanan notifikasi Jasindo via Bot."
        )
    except Exception as e:
        print(f"❌ Error Bot Start: {e}")

# --- HANDLERS (USER CLIENT - JAPRI) ---
@user_client.on(events.NewMessage(incoming=True))
async def handle_incoming_user(event):
    # Hanya proses jika chat pribadi (bukan grup/channel) dan bukan pesan keluar
    if event.out or not event.is_private:
        return

    sender = await event.get_sender()
    sender_name = getattr(sender, 'first_name', 'User')
    
    payload = {
        'chatId': str(event.chat_id),
        'messageId': str(event.id),
        'message': event.text or "",
        'sender_name': sender_name,
        'type': 'user_private_chat',
        'has_media': "true" if event.photo else "false"
    }

    async with httpx.AsyncClient(verify=False) as c:
        try:
            if event.photo:
                path = await event.download_media(file='/tmp/')
                try:
                    with open(path, 'rb') as f:
                        files = {'media': (os.path.basename(path), f, 'image/jpeg')}
                        await c.post(N8N_WEBHOOK, data=payload, files=files, timeout=15)
                finally:
                    if os.path.exists(path): os.remove(path)
            else:
                await c.post(N8N_WEBHOOK, json=payload, timeout=10)
        except Exception as e:
            print(f"❌ Error Webhook User Client: {e}")

# --- API ENDPOINTS ---

@router.post('/status')
async def check_status():
    bot_conn = bot_client.is_connected()
    user_conn = user_client.is_connected()
    user_auth = await user_client.is_user_authorized() if user_conn else False
    return {
        'bot_connected': bot_conn,
        'user_connected': user_conn,
        'user_authorized': user_auth
    }

@router.post('/login')
async def login(req: LoginRequest):
    if not user_client.is_connected():
        await user_client.connect()
    
    # Kirim kode OTP ke nomor HP User Account
    await user_client.send_code_request(req.phone)
    return {'status': 'otp_sent', 'message': 'Cek SMS atau Aplikasi Telegram Anda'}

@router.post('/verify')
async def verify(req: VerifyRequest):
    if not user_client.is_connected():
        await user_client.connect()
    
    await user_client.sign_in(req.phone, req.code)
    return {'status': 'login_success', 'message': 'User Account Jasindo Aktif'}

@router.post('/send_bc')
async def send_bc(req: MessageRequest):
    try:
        # Gunakan bot_client untuk broadcast agar lebih aman dari limit
        if not bot_client.is_connected():
            await bot_client.connect()

        clean_id = str(req.chat_id).replace('+', '').replace(' ', '')
        recipient = int(clean_id) if clean_id.replace('-', '').isdigit() else req.chat_id
        
        msg_text = ""
        markup = [] 

        if isinstance(req.message, dict) or not isinstance(req.message, str):
            data = req.message if isinstance(req.message, dict) else req.message.dict()
            parts = []
            if data.get('title'): parts.append(f"**{data['title']}**")
            parts.append(data.get('text', ''))
            if data.get('footer'): parts.append(f"__{data['footer']}__")
            msg_text = "\n\n".join(parts)
            
            raw_buttons = data.get('buttons', [])
            markup = [[Button.inline(b['text'], data=str(b['id']).encode())] for b in raw_buttons]
        else:
            msg_text = str(req.message)

        sent = await bot_client.send_message(
            recipient, 
            msg_text, 
            buttons=markup if markup else None, 
            parse_mode='md'
        )
        return {'status': 'sent', 'message_id': sent.id, 'via': 'bot_official'}

    except Exception as e:
        return {"status": "error", "detail": str(e)}

# --- STARTUP LOGIC ---
# Panggil fungsi ini di main.py saat startup FastAPI
async def start_telegram_clients():
    # Start Bot
    await bot_client.start(bot_token=BOT_TOKEN)
    print("🤖 Bot Official: Online")

    # Start User Account (Jika sudah login)
    await user_client.connect()
    if await user_client.is_user_authorized():
        await user_client.start()
        print("👤 User Account: Online")
    else:
        print("⚠️ User Account: Belum login. Silakan hit /telegram/login")