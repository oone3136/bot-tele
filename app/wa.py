# import asyncio
# import os
# import httpx
# import time
# from fastapi import FastAPI, HTTPException
# from fastapi.responses import FileResponse
# from selenium import webdriver
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.common.by import By
# from webdriver_manager.chrome import ChromeDriverManager

# app = FastAPI()

# last_processed_msg = None 

# options = webdriver.ChromeOptions()
# options.add_argument("--user-data-dir=./user-data")
# options.add_argument("--headless=new") 
# options.add_argument("--no-sandbox")
# options.add_argument("--disable-dev-shm-usage")

# driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
# driver.get("https://web.whatsapp.com")

# APP_ENV_WA = os.getenv('APP_ENV', 'development')
# if APP_ENV_WA == 'production':
#     N8N_WEBHOOK_WA = os.getenv('N8N_WEBHOOK_PROD')
#     print("RUNNING IN PRODUCTION MODE")
# else:
#     N8N_WEBHOOK_WA = os.getenv('N8N_WEBHOOK_DEV', "https://n8n.your-domain.com/webhook-test/...")
#     print("RUNNING IN DEVELOPMENT MODE")

# print(f"Webhook Active: {N8N_WEBHOOK_WA}")

# async def send_to_n8n(sender, message_text, msg_type, has_image=False, has_document=False, has_sticker=False):
#     payload = {
#         "sender": sender,
#         "message": message_text,
#         "type": msg_type,
#         "is_image": has_image,
#         "is_document": has_document,
#         "is_sticker": has_sticker,
#         "timestamp": time.time()
#     }
    
#     async with httpx.AsyncClient() as client:
#         try:
#             if N8N_WEBHOOK_WA:
#                 response = await client.post(N8N_WEBHOOK_WA, json=payload)
#                 print(f"Data terkirim ke n8n: {response.status_code}")
#             else:
#                 print("Error: Webhook URL tidak ditemukan di ENV")
#         except Exception as e:
#             print(f"Gagal kirim ke n8n: {e}")

# async def whatsapp_listener():
#     global last_processed_msg
#     print("WhatsApp Listener Started...")
#     while True:
#         try:
#             messages = driver.find_elements(By.CLASS_NAME, "copyable-text")
#             if messages:
#                 latest_msg = messages[-1]
#                 current_id = latest_msg.get_attribute("data-id")

#                 if current_id != last_processed_msg:
#                     last_processed_msg = current_id
                    
#                     header = driver.find_element(By.CSS_SELECTOR, "header div[dir='auto']")
#                     sender = header.text
                    
#                     is_img = len(latest_msg.find_elements(By.TAG_NAME, "img")) > 0
#                     is_sticker = len(latest_msg.find_elements(By.XPATH, ".//*[local-name()='svg' and @data-icon='sticker-placeholder']")) > 0
#                     is_doc = len(latest_msg.find_elements(By.XPATH, ".//*[@data-icon='document-generic' or @data-icon='pdf']")) > 0
                    
#                     msg_type = "text"
#                     if is_img: msg_type = "image"
#                     elif is_sticker: msg_type = "sticker"
#                     elif is_doc: msg_type = "document"

#                     await send_to_n8n(
#                         sender=sender,
#                         message_text=latest_msg.text,
#                         msg_type=msg_type,
#                         has_image=is_img,
#                         has_document=is_doc,
#                         has_sticker=is_sticker
#                     )
#         except Exception as e:
#             pass
#         await asyncio.sleep(2)

# # --- ROUTES ---
# @app.on_event("startup")
# async def startup_event():
#     asyncio.create_task(whatsapp_listener())

# @app.post("/send-chat")
# async def send_chat(phone: str, message: str):
#     try:
#         clean_phone = "".join(filter(str.isdigit, phone))
#         link = f"https://web.whatsapp.com/send?phone={clean_phone}&text={message}"
#         driver.get(link)
#         time.sleep(5) 
        
#         send_button = driver.find_element(By.XPATH, "//span[@data-icon='send']")
#         send_button.click()
        
#         return {"status": "sent", "to": clean_phone, "message": message}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Gagal kirim: {str(e)}")

# @app.get("/get-qr")
# async def get_qr():
#     try:
#         driver.save_screenshot("current_qr.png")
#         return FileResponse("current_qr.png", media_type="image/png")
#     except Exception as e:
#         return {"status": "error", "message": "Gagal mengambil QR"}