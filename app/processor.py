from datetime import datetime
from thefuzz import process
import re

def dapatkan_salam_waktu():
    # Mengambil jam saat ini (format 24 jam)
    jam = datetime.now().hour
    
    if 4 <= jam < 11:
        return "Selamat pagi"
    elif 11 <= jam < 15:
        return "Selamat siang"
    elif 15 <= jam < 18:
        return "Selamat sore"
    else:
        return "Selamat malam"

def sapaan_cerdas(teks):
    teks_low = teks.lower().strip()
    
    salam_religi = ["assalamualaikum", "assalamu'alaikum", "asalamualikum", "ass", "salam"]
  
    hasil_salam, skor_salam = process.extractOne(teks_low, salam_religi)
    
    if skor_salam > 80:
        return "Wa'alaikumussalam"

    db_sapaan = ["hallo", "hello", "hi", "pagi", "siang", "sore", "malam", "hai"]
    hasil, skor = process.extractOne(teks_low, db_sapaan)
    
    if skor > 80:
        salam_dynamic = dapatkan_salam_waktu()
        return f"{salam_dynamic}! Ada yang bisa saya bantu?"
    
    return "Halo! Maaf saya belum mengerti sapaan itu."

def ekstrak_registrasi(teks):
    teks_bersih = re.sub(r'[\.\,:\-\n\r\t]', ' ', teks)
    words = [w.strip() for w in teks_bersih.split() if w.strip()]
    
    data = {"username": None, "nama": None, "kota": None}
    
    for i, word in enumerate(words):
        w_low = word.lower()
        if "user" in w_low and i+1 < len(words):
            data["username"] = words[i+1]
        elif "nama" in w_low and i+1 < len(words):
            data["nama"] = words[i+1]
        elif "kota" in w_low or "asal" in w_low and i+1 < len(words):
            data["kota"] = words[i+1]

    if not data["username"] and len(words) >= 3:
        data["username"] = words[0]
        data["kota"] = words[-1]
        data["nama"] = " ".join(words[1:-1])

    return data
