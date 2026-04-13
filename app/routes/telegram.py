from typing import List, Any, Optional, Union
import os, asyncio, httpx, io
from fastapi import APIRouter, HTTPException
from telethon import TelegramClient, events
from pydantic import BaseModel
from telethon.sessions import MemorySession

router = APIRouter(prefix="/telegram", tags=["Telegram Operations"])

# --- CONFIG ---
API_ID = int(os.getenv('TELEGRAM_API_ID', 37801379))
API_HASH = os.getenv('TELEGRAM_API_HASH', 'e6c362149afcf16c1c10cb53b7cb984a')
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '8579601824:AAFO9KHocCIumFFnMrEuHoVrZpFZX79aab0')
APP_ENV = os.getenv('APP_ENV', 'development')

N8N_WEBHOOK_DEV = os.getenv('N8N_WEBHOOK_DEV', 'https://n8n.asuransijasindo.co.id/webhook/telegram')

N8N_WEBHOOK_PROD = os.getenv('N8N_WEBHOOK_PROD', 'https://n8n.asuransijasindo.co.id/webhook/telegram-prod')

N8N_WEBHOOK = N8N_WEBHOOK_PROD if APP_ENV == 'production' else N8N_WEBHOOK_DEV

print(f"🚀 Running in {APP_ENV} mode. Webhook: {N8N_WEBHOOK}")

bot_client = TelegramClient(MemorySession(), API_ID, API_HASH)
http_client = httpx.AsyncClient(verify=False, timeout=30)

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
        try:
            reply_msg = await event.get_reply_message()
            if reply_msg:
                return {
                    'reply_to_msg_id': str(reply_msg.id),
                    'reply_text': reply_msg.text or ""
                }
        except: pass
    return {'reply_to_msg_id': None, 'reply_text': None}


@bot_client.on(events.NewMessage(incoming=True)) 
async def bot_handler(event):
    print(f"Ada pesan masuk: {event.text}")
    sender = await event.get_sender()
    if sender and sender.bot: 
        return 

    try:
        reply_data = await get_reply_data(event)
        
        payload = {
            'chatId': str(event.chat_id),
            'messageId': str(event.id),
            'message': event.text or "",
            'sender_name': getattr(sender, 'first_name', 'User'),
            'type': 'private' if event.is_private else 'group',
            'has_media': "true" if event.media else "false",
            **reply_data 
        }

        if event.media:
            buffer = io.BytesIO()
            await event.download_media(file=buffer)
            buffer.seek(0)
            
            files = {'file': ('media.jpg', buffer, 'image/jpeg')}
            form_data = {k: str(v) for k, v in payload.items() if v is not None}
            
            await http_client.post(N8N_WEBHOOK, data=form_data, files=files)
        else:
            await http_client.post(N8N_WEBHOOK, json=payload)
            
        print(f"✅ Pesan dari {payload['sender_name']} diteruskan ke n8n (Reply: {payload['reply_to_msg_id']})")
        
    except Exception as e:
        print(f"❌ Error forward ke n8n: {e}")

# Tambahkan ini untuk melihat semua aktivitas masuk dari Telegram
@bot_client.on(events.Raw())
async def raw_handler(update):
    print(f"DEBUG RAW: {type(update).__name__}")

@router.post('/send-bot')
async def send_via_bot(req: MessageRequest):
    try:
        if not bot_client.is_connected():
            await bot_client.start(bot_token=BOT_TOKEN)

        target = str(req.chat_id).strip()
        recipient = int(target) if target.replace('-', '').isdigit() else target
        
        msg_text = req.message.get('text', '') if isinstance(req.message, dict) else str(req.message)
        
        await asyncio.sleep(0.5) 

        sent = await bot_client.send_message(recipient, msg_text, parse_mode='md')
        return {'status': 'success', 'msg_id': sent.id}
    except Exception as e:
        print(f"❌ Send Error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

async def start_bot():
    await bot_client.start(bot_token=BOT_TOKEN)
    print("🤖 Jasindo Bot is running...")
    