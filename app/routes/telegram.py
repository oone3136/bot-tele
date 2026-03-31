from typing import List, Any, Optional, Union
import os, asyncio, httpx, random
from fastapi import APIRouter
from telethon import TelegramClient, events, Button
from pydantic import BaseModel
import asyncio

router = APIRouter(prefix="/telegram", tags=["Telegram Operations"])

api_id = 34612827
api_hash = 'ef639f8a5b28c3dadb87c496062d308c'
BOT_TOKEN = '8600839738:AAFGnqExWQE-Kp41q44GVVmeUQVf490-QPs'


APP_ENV = os.getenv('APP_ENV', 'development')
if APP_ENV == 'production':
    N8N_WEBHOOK = os.getenv('N8N_WEBHOOK_PROD')
    print("RUNNING IN PRODUCTION MODE")
else:
    N8N_WEBHOOK = os.getenv('N8N_WEBHOOK_DEV')
    print("RUNNING IN DEVELOPMENT MODE")

print(f" Webhook Active: {N8N_WEBHOOK}")

class LoginRequest(BaseModel):
    phone: str

class VerifyRequest(BaseModel):
    phone: str
    code: str

class MessageRequest(BaseModel):
    chat_id: str
    message: str

class ButtonItem(BaseModel):
    id: str
    text: str

class Payload(BaseModel):
    text: str
    buttons: List[ButtonItem]

class MessageContent(BaseModel):
    title: Optional[str] = ""
    text: str
    footer: Optional[str] = ""
    buttons: Optional[List[ButtonItem]] = []

class MessageRequest(BaseModel):
    chat_id: str
    message: Union[str, MessageContent, Any]


client = TelegramClient('bot_session', api_id, api_hash)

@router.get("startup")
async def startup_event():
    # Inilah tempat melakukan await .start() yang benar
    await client.start(bot_token=BOT_TOKEN)
    print("🚀 Jasindo Telegram Bot is Ready!")

@router.get("shutdown")
async def shutdown_event():
    await client.disconnect()

@client.on(events.NewMessage)
async def debug_handler(event):
    print(f"DEBUG: Ada pesan masuk: {event.raw_text}")

async def start_bot():
    await client.start(bot_token=BOT_TOKEN)
    print("Bot is running via MTProto...")

@client.on(events.NewMessage(pattern='/start'))
async def start_handler(event):
    try:
        sender = await event.get_sender()
        chat_id = event.chat_id
        sender_name = getattr(sender, 'first_name', 'User')
        
        print(f"✅ User baru terdaftar: {sender_name} (ID: {chat_id})")

        payload = {
            'chatId': str(chat_id),
            'sender_name': sender_name,
            'username': getattr(sender, 'username', ''),
            'type': 'user_registration', 
            'date': str(event.date),
            'text': event.raw_text 
        }

        # Kirim ke n8n Webhook
        async with httpx.AsyncClient(verify=False) as c:
            await c.post(N8N_WEBHOOK, json=payload, timeout=10)
            
        # Balasan ke User
        await event.respond(
            f"Halo **{sender_name}**!\n\n"
            "Terima kasih telah mengaktifkan layanan notifikasi Jasindo. "
            "Sekarang Anda dapat menerima update penagihan dan informasi lainnya langsung di sini."
        )

    except Exception as e:
        print(f"❌ Error in start_handler: {e}")


# client = TelegramClient('sessions/jasindo', api_id, api_hash)

# @client.on(events.NewMessage(incoming=True))
# async def handle_incoming(event):
#     if event.out:
#         return
#     print("[DEBUG] INCOMING MESSAGE FULL OBJECT:")
#     print(event.message.to_dict())

#     reply_to_id = event.reply_to.reply_to_msg_id if event.reply_to else None
#     sender = await event.get_sender()

#     payload = {
#         'chatId': str(event.chat_id),
#         'messageId': str(event.id),
#         'message': event.text or "",
#         'sender_name': getattr(sender, 'first_name', 'User'),
#         'is_reply': str(event.is_reply),
#         'reply_to_id': str(reply_to_id) if reply_to_id else "",
#         'date': str(event.date),
#         'has_media': "false"
#     }

#     async with httpx.AsyncClient(verify=False) as c:
#         try:
#             if event.photo:
#                 print("📸 [MEDIA] Detecting photo, downloading...", flush=True)
#                 payload['has_media'] = "true"

#                 path = await event.download_media(file='/tmp/')

#                 try:
#                     with open(path, 'rb') as f:
#                         files = {'media': (os.path.basename(path), f, 'image/jpeg')}
#                         r = await c.post(N8N_WEBHOOK, data=payload, files=files, timeout=15)
#                     print(f"[N8N] Webhook Media sent: {r.status_code}", flush=True)
#                 finally:
#                     if os.path.exists(path):
#                         os.remove(path)
#             else:
#                 r = await c.post(N8N_WEBHOOK, json=payload, timeout=10)
#                 print(f"📡 [N8N] Webhook Text sent: {r.status_code}", flush=True)

#         except Exception as e:
#             print(f" [N8N] Error Detail: {type(e).__name__} - {e}", flush=True)

# --- ENDPOINTS ---

@client.on(events.CallbackQuery)
async def handle_callback(event):
    try:
        sender = await event.get_sender()
        choice_id = event.data.decode('utf-8')
        
        original_msg_id = event.message_id 

        print(f"🔘 [CALLBACK] User {sender.id} klik tombol: {choice_id} pada pesan: {original_msg_id}")

        payload = {
            'chatId': str(event.chat_id),
            'sender_name': getattr(sender, 'first_name', 'User'),
            'button_id': choice_id,
            'original_msg_id': str(original_msg_id),
            'type': 'callback_query',
            'date': str(event.date)
        }

        async with httpx.AsyncClient(verify=False) as c:
            await c.post(N8N_WEBHOOK, json=payload, timeout=10)

        msg_feedback = ""
        if choice_id == "1": msg_feedback = "Silakan tulis aktivitas Anda (Reply pesan ini)."
        elif choice_id == "2": msg_feedback = "Silakan kirim foto bukti bayar (Reply pesan ini)."
        
        await event.answer(text=msg_feedback, alert=False)

    except Exception as e:
        print(f"❌ Error Callback: {e}")

@client.on(events.NewMessage(incoming=True))
async def handle_incoming(event):
    if event.out: return

    sender = await event.get_sender()
    
    reply_to_id = None
    if event.reply_to:
        reply_to_id = event.reply_to.reply_to_msg_id

    payload = {
        'chatId': str(event.chat_id),
        'messageId': str(event.id),
        'message': event.text or "",
        'sender_name': getattr(sender, 'first_name', 'User'),
        'reply_to_id': str(reply_to_id) if reply_to_id else None, 
        'type': 'new_message',
        'has_media': "false"
    }

    async with httpx.AsyncClient(verify=False) as c:
        try:
            if event.photo:
                payload['has_media'] = "true"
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
            print(f"❌ Error Webhook: {e}")

@router.post('/status')
async def check_status():
    connected = client.is_connected()
    authorized = await client.is_user_authorized() if connected else False
    return {'connected': connected, 'authorized': authorized}

@router.post('/login')
async def login(req: LoginRequest):
    if not client.is_connected():
        await client.connect()
    
    await client.send_code_request(req.phone)
    return {'status': 'code_sent', 'phone': req.phone}

@router.post('/verify')
async def verify(req: VerifyRequest):
    
    await client.sign_in(req.phone, req.code)
    
    if not asyncio.get_event_loop().is_running():
         asyncio.create_task(client.run_until_disconnected())
    return {'status': 'login_success'}

@router.post('/send_bc')
async def send_bc(req: MessageRequest):
    try:
        clean_id = str(req.chat_id).replace('+', '').replace(' ', '')
        recipient = int(clean_id) if clean_id.replace('-', '').isdigit() else req.chat_id
        
        msg_text = ""
        markup = [] 

        if hasattr(req.message, 'dict') or isinstance(req.message, dict):
            data = req.message if isinstance(req.message, dict) else req.message.dict()
            
            title = data.get('title', '')
            body_text = data.get('text', '')
            footer = data.get('footer', '')
            
            parts = []
            if title: parts.append(f"**{title}**")
            if body_text: parts.append(body_text)
            if footer: parts.append(f"__{footer}__")
            msg_text = "\n\n".join(parts)
            
            raw_buttons = data.get('buttons', [])
            for btn in raw_buttons:
                markup.append([Button.inline(btn['text'], data=str(btn['id']).encode('utf-8'))])
        else:
            msg_text = str(req.message)

        sent = await client.send_message(
            recipient, 
            msg_text, 
            buttons=markup if markup else None, 
            parse_mode='md',
            link_preview=False
        )

        return {'status': 'sent', 'message_id': sent.id}

    except Exception as e:
        print(f"❌ Detail Error: {e}")
        return {"status": "error", "detail": str(e)}

@router.post('/send')
async def send(req: MessageRequest):
    try:
        if req.chat_id.startswith('@'):
            recipient = req.chat_id
        else:
            clean_id = req.chat_id.replace('+', '').replace(' ', '')
            recipient = int(clean_id) if clean_id.replace('-', '').isdigit() else req.chat_id

        async with client.action(recipient, 'typing'):
            import random
            delay = random.uniform(2, 4)
            await asyncio.sleep(delay)

            sent = await client.send_message(recipient, req.message)

        return {
            'status': 'sent',
            'to': req.chat_id,
            'message_id': sent.id,
            'peer_id': str(sent.peer_id.user_id if hasattr(sent.peer_id, 'user_id') else sent.peer_id),
            'date': str(sent.date),
            'delay': delay
        }
    
    except Exception as e:
        print(f"[ERROR] Gagal mengirim pesan: {e}", flush=True)
        return {'status': 'error', 'message': str(e)}