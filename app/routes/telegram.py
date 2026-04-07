from typing import List, Any, Optional, Union
import os, asyncio, httpx, io
from fastapi import APIRouter, HTTPException
from telethon import TelegramClient, events, Button
from pydantic import BaseModel
from datetime import datetime
from pathlib import Path

router = APIRouter(prefix="/telegram", tags=["Telegram Operations"])

API_ID = int(os.getenv('TELEGRAM_API_ID', 34612827))
API_HASH = os.getenv('TELEGRAM_API_HASH', 'ef639f8a5b28c3dadb87c496062d308c')
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '8579601824:AAFO9KHocCIumFFnMrEuHoVrZpFZX79aab0')

SESSION_DIR = Path("/code/sessions")

APP_ENV = os.getenv('APP_ENV', 'development')
N8N_WEBHOOK_DEV = os.getenv('N8N_WEBHOOK_DEV', 'https://n8n.asuransijasindo.co.id/webhook/telegram-dev')
N8N_WEBHOOK_PROD = os.getenv('N8N_WEBHOOK_PROD', 'https://n8n.asuransijasindo.co.id/webhook/telegram-prod')

N8N_WEBHOOK = N8N_WEBHOOK_PROD if APP_ENV == 'production' else N8N_WEBHOOK_DEV
print(f"🚀 Running in {APP_ENV} mode. Webhook: {N8N_WEBHOOK}")

bot_client = TelegramClient(os.path.join(SESSION_DIR, 'bot_official'), API_ID, API_HASH)
user_client = TelegramClient(os.path.join(SESSION_DIR, 'user_account'), API_ID, API_HASH)

BOT_ID = None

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

async def get_reply_data(event):
    if event.is_reply:
        reply_msg = await event.get_reply_message()
        if reply_msg:
            return {
                'reply_to_msg_id': str(reply_msg.id),
                'reply_text': reply_msg.text or ""
            }
    return {'reply_to_msg_id': None, 'reply_text': None}

@bot_client.on(events.NewMessage(incoming=True))
async def bot_handler(event):
    await process_and_send_to_n8n(event, "bot_system_message")

@user_client.on(events.NewMessage()) 
async def user_handler(event):
    global BOT_ID
    
    if event.chat_id == BOT_ID:
        return 
    if event.out: 
        return

    sender = await event.get_sender()
    if getattr(sender, 'bot', False) and event.is_private:
        return
    await process_and_send_to_n8n(event, "user_private_chat")


async def process_and_send_to_n8n(event, source_type):
    try:
        reply_data = await get_reply_data(event)
        sender = await event.get_sender()
        
        print(f"DEBUG: Event Media Check -> {event.media}")
        
        payload = {
            'chatId': str(event.chat_id),
            'messageId': str(event.id),
            'message': event.text or "",
            'sender_name': getattr(sender, 'first_name', 'User'),
            'type': source_type, 
            'has_media': "true" if event.media else "false",
            **reply_data
        }

        form_data = {k: str(v) for k, v in payload.items()}

        async with httpx.AsyncClient(verify=False) as client:
            if event.media:
                media_buffer = io.BytesIO()
                path = await event.download_media(file=media_buffer)
                
                if path is not None or event.photo:
                    media_buffer.seek(0)
                    
                    if event.photo:
                        filename, content_type = "image.jpg", "image/jpeg"
                    elif event.document:
                        content_type = event.document.mime_type or "application/octet-stream"
                        filename = "file"
                        for attr in event.document.attributes:
                            if hasattr(attr, 'file_name'): filename = attr.file_name
                    else:
                        filename, content_type = "file", "application/octet-stream"

                    files = {'file': (filename, media_buffer, content_type)}
                    
                    response = await client.post(N8N_WEBHOOK, data=form_data, files=files, timeout=60)
                else:
                    print("Media terdeteksi tapi gagal didownload.")
                    response = await client.post(N8N_WEBHOOK, json=payload, timeout=10)
            else:
                response = await client.post(N8N_WEBHOOK, json=payload, timeout=10)
                
        print(f" Sent from {source_type}: {event.id} | Status: {response.status_code}")
        
    except Exception as e:
        print(f" Error {source_type}: {e}")


@router.post('/status')
async def check_status():
    bot_conn = bot_client.is_connected()
    user_conn = user_client.is_connected()
    
    user_auth = False
    if user_conn:
        try:
            user_auth = await user_client.is_user_authorized()
        except Exception:
            user_auth = False
    return {
        'bot_connected': bot_conn,
        'user_connected': user_auth, 
        'user_authorized': user_auth,
    }

@router.post('/login')
async def login(req: LoginRequest):
    session_path = 'sessions/user_jasindo.session'
    
    try:
        if user_client.is_connected():
            await user_client.disconnect()
        if os.path.exists(session_path):
            os.remove(session_path)
            if os.path.exists(f"{session_path}-journal"):
                os.remove(f"{session_path}-journal")
            print(f" Session lama '{session_path}' telah dihapus.")
        await user_client.connect()
        await user_client.send_code_request(req.phone)
        
        return {
            'status': 'otp_sent', 
            'message': 'Session dibersihkan. Cek SMS atau Aplikasi Telegram Anda'
        }
        
    except Exception as e:
        print(f"❌ Error saat login: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post('/verify')
async def verify(req: VerifyRequest):
    if not user_client.is_connected():
        await user_client.connect()
    
    await user_client.sign_in(req.phone, req.code)
    return {'status': 'login_success', 'message': 'User Account Jasindo Aktif'}

@router.post('/send-bot')
async def send_via_bot(req: MessageRequest):
    try:
        if not bot_client.is_connected(): 
            await bot_client.connect()

    
        recipient = int(req.chat_id) if req.chat_id.replace('-', '').isdigit() else req.chat_id
        
        msg_text = ""
        markup = None
        if isinstance(req.message, dict):
            msg_text = req.message.get('text', '')
            raw_buttons = req.message.get('buttons', [])
            if raw_buttons:
                markup = [[Button.inline(b['text'], data=str(b['id']).encode())] for b in raw_buttons]
        else:
            msg_text = str(req.message)

        sent = await bot_client.send_message(recipient, msg_text, buttons=markup, parse_mode='md')
        return {'status': 'success', 'via': 'bot', 'msg_id': sent.id}

    except Exception as e:
        print(f"❌ Bot Error: {e}")
        raise HTTPException(status_code=400, detail=f"Bot Gagal: {str(e)}")


@router.post('/send-user')
async def send_via_user(req: MessageRequest):
    try:
        if not user_client.is_connected(): 
            await user_client.connect()
        
        if not await user_client.is_user_authorized():
            raise HTTPException(status_code=401, detail="User Account belum login/verify")

        target = req.chat_id.replace(' ', '').replace('+', '')
        recipient = int(target) if target.isdigit() else target

        msg_text = req.message['text'] if isinstance(req.message, dict) else str(req.message)
        
        sent = await user_client.send_message(recipient, msg_text, parse_mode='md')
        return {'status': 'success', 'via': 'user_account', 'msg_id': sent.id}

    except Exception as e:
        print(f"❌ User Client Error: {e}")
        raise HTTPException(status_code=400, detail=f"Japri Gagal: {str(e)}")
    

async def start_telegram_clients():
    global BOT_ID
    try:
        if not bot_client.is_connected():
            await bot_client.start(bot_token=BOT_TOKEN)
        
        me = await bot_client.get_me()
        BOT_ID = me.id
        print(f"🤖 Bot Official: Online (ID: {BOT_ID})")
    except Exception as e:
        print(f"❌ Gagal start Bot: {e}")
    try:
        await user_client.connect()
        is_authorized = await user_client.is_user_authorized()
        
        if is_authorized:
            await user_client.start()
            print("👤 User Account: Online")
        else:
            print("⚠️ User Account: Belum login. Silakan hit /telegram/login")
            
    except Exception as e:
        print(f"ℹ️ User Account: Standby (Status: {e})")