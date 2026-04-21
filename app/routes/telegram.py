from typing import List, Any, Optional, Union
import os, asyncio, httpx, io, logging
from fastapi import APIRouter, HTTPException
from telethon import TelegramClient, events, Button
from pydantic import BaseModel

logging.getLogger('telethon.network.mtprotosender').setLevel(logging.WARNING)

router = APIRouter(prefix="/telegram", tags=["Telegram Operations"])

# --- CONFIG ---
API_ID = int(os.getenv('TELEGRAM_API_ID', 37801379))
API_HASH = os.getenv('TELEGRAM_API_HASH', 'e6c362149afcf16c1c10cb53b7cb984a')
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '8579601824:AAFO9KHocCIumFFnMrEuHoVrZpFZX79aab0')
APP_ENV = os.getenv('APP_ENV', 'development')

N8N_WEBHOOK_DEV = os.getenv('N8N_WEBHOOK_DEV', 'https://n8n.asuransijasindo.co.id/webhook/telegram')
N8N_WEBHOOK_PROD = os.getenv('N8N_WEBHOOK_PROD', 'https://n8n.asuransijasindo.co.id/webhook/telegram-prod')
N8N_WEBHOOK = N8N_WEBHOOK_PROD if APP_ENV == 'production' else N8N_WEBHOOK_DEV

bot_client = TelegramClient(
    'jasindo_bot_session', 
    API_ID, 
    API_HASH,
    connection_retries=None,
    retry_delay=2,
    auto_reconnect=True
)
http_client = httpx.AsyncClient(verify=False, timeout=60) 

class ButtonItem(BaseModel):
    id: str
    text: str

class MessageRequest(BaseModel):
    chat_id: str
    message: Any

async def forward_to_n8n(payload: dict, files=None):
    try:
        if files:
            form_data = {k: str(v) for k, v in payload.items() if v is not None}
            response = await http_client.post(N8N_WEBHOOK, data=form_data, files=files)
        else:
            response = await http_client.post(N8N_WEBHOOK, json=payload)
        
        print(f" [{payload['type']}] Sent to n8n: {response.status_code}")
    except Exception as e:
        print(f" Failed to forward to n8n: {e}")

async def get_reply_info(event):
    if event.is_reply:
        try:
            reply_msg = await event.get_reply_message()
            if reply_msg:
                data = {
                    'reply_to_msg_id': str(reply_msg.id),
                    'reply_text': reply_msg.text or "",
                    'is_button_reply': False,
                    'button_text': None
                }
                
                if reply_msg.buttons:
                    for row in reply_msg.buttons:
                        for button in row:
                            if event.text == button.text:
                                data['is_button_reply'] = True
                                data['button_text'] = button.text
                                break
                
                return data
        except Exception as e:
            print(f"Error getting reply info: {e}")
            
    return {
        'reply_to_msg_id': None, 
        'reply_text': None, 
        'is_button_reply': False, 
        'button_text': None
    }

@bot_client.on(events.NewMessage(incoming=True)) 
async def bot_handler(event):
    sender = await event.get_sender()
    if sender and sender.bot: return 

    print(f" Pesan Masuk: {event.raw_text}")
    reply_data = await get_reply_info(event)
    
    payload = {
        'type': 'new_message',
        'chatId': str(event.chat_id),
        'messageId': str(event.id),
        'content': event.raw_text or "",
        'sender_name': getattr(sender, 'first_name', 'User'),
        'sender_id': str(event.sender_id),
        'is_group': not event.is_private,
        'has_media': "true" if event.media else "false",
        **reply_data
    }

    files = None
    if event.media:
        buffer = io.BytesIO()
        await event.download_media(file=buffer)
        buffer.seek(0)
        files = {'file': ('media.jpg', buffer, 'image/jpeg')}

    await forward_to_n8n(payload, files)

@bot_client.on(events.CallbackQuery)
async def callback_handler(event):
    sender = await event.get_sender()
    msg = await event.get_message()
    data = event.data.decode('utf-8')
    
    print(f"🔘 Tombol Diklik: {data}")

    payload = {
        'type': 'button_click',
        'chatId': str(event.chat_id),
        'messageId': str(msg.id) if msg else str(event.id),
        'content': data,
        'sender_name': getattr(sender, 'first_name', 'User'),
        'sender_id': str(event.sender_id),
        'original_text': msg.text if msg else "", 
        'is_group': not event.is_private
    }
    
    await forward_to_n8n(payload)
    await event.answer(f"Memproses: {data}")

@router.post('/send-bot')
async def send_via_bot(req: MessageRequest):
    try:
        if not bot_client.is_connected():
            await bot_client.connect()

        target = str(req.chat_id).strip()
        try:
            if target.startswith('62'):
                recipient = await bot_client.get_entity(f"+{target}")
            else:
                recipient = await bot_client.get_entity(target)
        except:
            recipient = int(target) if target.replace('-', '').isdigit() else target
        
        buttons = None
        msg_text = ""

        if isinstance(req.message, dict):
            msg_text = req.message.get('text', '')
            raw_buttons = req.message.get('buttons', [])
            if raw_buttons:
                all_buttons = [Button.inline(b.get('text'), b.get('id')) for b in raw_buttons]
                buttons = [all_buttons[i:i + 2] for i in range(0, len(all_buttons), 2)]
        else:
            msg_text = str(req.message)

        sent = await bot_client.send_message(recipient, msg_text, buttons=buttons, parse_mode='md')
        return {'status': 'success', 'msg_id': sent.id}
    except Exception as e:
        print(f"❌ Send Error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

async def start_bot():
    await bot_client.start(bot_token=BOT_TOKEN)
    print("🤖 Jasindo Bot is running...")