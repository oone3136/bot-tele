import os, asyncio, httpx, random
from fastapi import APIRouter
from telethon import TelegramClient, events
from pydantic import BaseModel

router = APIRouter(prefix="/telegram", tags=["Telegram Operations"])

# Load Config
api_id = 34612827
api_hash = 'ef639f8a5b28c3dadb87c496062d308c'
N8N_WEBHOOK = os.getenv('N8N_WEBHOOK_DEV')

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
    if event.out: return
    sender = await event.get_sender()
    payload = {
        'chatId': str(event.chat_id),
        'message': event.text or "",
        'sender_name': getattr(sender, 'first_name', 'User'),
        'date': str(event.date)
    }
    async with httpx.AsyncClient(verify=False) as c:
        try:
            if N8N_WEBHOOK:
                r = await c.post(N8N_WEBHOOK, json=payload, timeout=10)
                print(f"📡 Sent to N8N: {r.status_code}")
        except Exception as e:
            print(f"❌ Error N8N: {e}")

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
async def send(req: MessageRequest):
    try:
        recipient = int(req.chat_id) if req.chat_id.isdigit() else req.chat_id
        async with client.action(recipient, 'typing'):
            await asyncio.sleep(random.uniform(1, 3))
            sent = await client.send_message(recipient, req.message)
        return {'status': 'sent', 'message_id': sent.id}
    except Exception as e:
        return {'status': 'error', 'message': str(e)}