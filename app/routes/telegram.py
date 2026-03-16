import os, asyncio, httpx, random
from fastapi import APIRouter
from telethon import TelegramClient, events
from pydantic import BaseModel

router = APIRouter(prefix="/telegram", tags=["Telegram Operations"])

# Load Config
api_id = 34612827
api_hash = 'ef639f8a5b28c3dadb87c496062d308c'
APP_ENV = os.getenv('APP_ENV', 'development')
if APP_ENV == 'production':
    N8N_WEBHOOK = os.getenv('N8N_WEBHOOK_PROD')
    print("RUNNING IN PRODUCTION MODE")
else:
    N8N_WEBHOOK = os.getenv('N8N_WEBHOOK_DEV')
    print("RUNNING IN DEVELOPMENT MODE")

print(f" Webhook Active: {N8N_WEBHOOK}")

# --- MODELS ---
class LoginRequest(BaseModel):
    phone: str

class VerifyRequest(BaseModel):
    phone: str
    code: str

class MessageRequest(BaseModel):
    chat_id: str
    message: str

# --- INITIALIZATION ---
client = TelegramClient('sessions/jasindo', api_id, api_hash)

# --- LISTENER ---
@client.on(events.NewMessage(incoming=True))
async def handle_incoming(event):
    if event.out:
        return
    print("[DEBUG] INCOMING MESSAGE FULL OBJECT:")
    print(event.message.to_dict())

    reply_to_id = event.reply_to.reply_to_msg_id if event.reply_to else None
    sender = await event.get_sender()

    payload = {
        'chatId': str(event.chat_id),
        'messageId': str(event.id),
        'message': event.text or "",
        'sender_name': getattr(sender, 'first_name', 'User'),
        'is_reply': str(event.is_reply),
        'reply_to_id': str(reply_to_id) if reply_to_id else "",
        'date': str(event.date),
        'has_media': "false"
    }

    async with httpx.AsyncClient(verify=False) as c:
        try:
            if event.photo:
                print("📸 [MEDIA] Detecting photo, downloading...", flush=True)
                payload['has_media'] = "true"

                # Download ke folder /tmp
                path = await event.download_media(file='/tmp/')

                try:
                    with open(path, 'rb') as f:
                        # Kirim sebagai multipart/form-data
                        files = {'media': (os.path.basename(path), f, 'image/jpeg')}
                        r = await c.post(N8N_WEBHOOK, data=payload, files=files, timeout=15)
                    print(f"[N8N] Webhook Media sent: {r.status_code}", flush=True)
                finally:
                    # Hapus file setelah dikirim agar storage tidak penuh
                    if os.path.exists(path):
                        os.remove(path)
            else:
                # Kirim sebagai JSON biasa jika hanya teks
                r = await c.post(N8N_WEBHOOK, json=payload, timeout=10)
                print(f"📡 [N8N] Webhook Text sent: {r.status_code}", flush=True)

        except Exception as e:
            print(f" [N8N] Error Detail: {type(e).__name__} - {e}", flush=True)

# --- ENDPOINTS ---

@router.post('/status')
async def check_status():
    connected = client.is_connected()
    authorized = await client.is_user_authorized() if connected else False
    return {'connected': connected, 'authorized': authorized}

@router.post('/login')
async def login(req: LoginRequest):
    if not client.is_connected():
        await client.connect()
    # Mengirim kode OTP ke Telegram user
    await client.send_code_request(req.phone)
    return {'status': 'code_sent', 'phone': req.phone}

@router.post('/verify')
async def verify(req: VerifyRequest):
    # Verifikasi kode yang dimasukkan user
    await client.sign_in(req.phone, req.code)
    # Jalankan listener agar bot mulai mendengarkan pesan masuk
    if not asyncio.get_event_loop().is_running():
         asyncio.create_task(client.run_until_disconnected())
    return {'status': 'login_success'}

@router.post('/send')
async def send(chat_id: str, message: str):
    try:
        if chat_id.startswith('@'):
            recipient = chat_id
        else:
            clean_id = chat_id.replace('+', '').replace(' ', '')
            recipient = int(clean_id) if clean_id.replace('-', '').isdigit() else chat_id

        async with client.action(recipient, 'typing'):
            import random
            delay = random.uniform(2, 4)
            await asyncio.sleep(delay)

            sent = await client.send_message(recipient, message)

        return {
            'status': 'sent',
            'to': chat_id,
            'message_id': sent.id,
            'peer_id': str(sent.peer_id.user_id if hasattr(sent.peer_id, 'user_id') else sent.peer_id),
            'date': str(sent.date),
            'delay': delay
        }
    except Exception as e:
        print(f"[ERROR] Gagal mengirim pesan: {e}", flush=True)
        return {'status': 'error', 'message': str(e)}