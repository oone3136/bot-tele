from datetime import datetime, timedelta, timezone
from numpy import random
from pydantic import json
from thefuzz import process, fuzz
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
import re
import os 
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PATH_JSON = os.path.join(BASE_DIR, 'responses.json')

with open(PATH_JSON, 'r', encoding='utf-8') as file:
    responses_db = json.load(file)

factory = StemmerFactory()
stemmer = factory.create_stemmer()

# --- FUNGSI HELPER ---
def dapatkan_waktu_info():
    now_utc = datetime.now(timezone.utc)
    
    wib_tz = timezone(timedelta(hours=7))
    now_jakarta = now_utc.astimezone(wib_tz)
    
    jam_int = now_jakarta.hour
    jam_str = now_jakarta.strftime("%H:%M")
    
    if 4 <= jam_int < 11:
        status = "pagi"
    elif 11 <= jam_int < 15:
        status = "siang"
    elif 15 <= jam_int < 18:
        status = "sore"
    else:
        status = "malam"
    
    return status, jam_str

async def sapaan_cerdas(teks: str, nama_user: str = "User"):
    teks_low = teks.lower().strip()
    teks_stemmed = stemmer.stem(teks_low)
    status_waktu, jam_skrg = dapatkan_waktu_info()

    salam_religi = ["assalamualaikum", "assalamualikum", "salam"]
    _, skor_salam = process.extractOne(teks_low, salam_religi)
    if skor_salam > 80:
        return str(random.choice(responses_db["religi"])).format(nama=nama_user), "religi"

    intent_terdeteksi = None
    urgensi_high = False
    konfirmasi = None

    order_of_intent = ["nasabah_tidak_ada", "konfirmasi_bayar", "cicilan", "janji_temu"]

    for itn in order_of_intent:
        keywords = responses_db["brain_logic"]["intent"][itn]
        if any(word in teks_low or word in teks_stemmed for word in keywords):
            intent_terdeteksi = itn
            break
            
    if any(word in teks_low for word in responses_db["brain_logic"]["urgensi"]["high"]):
        urgensi_high = True
        
    for kf, keywords in responses_db["brain_logic"]["konfirmasi"].items():
        if any(word in teks_low for word in keywords):
            konfirmasi = kf
            break

    if urgensi_high:
        template = responses_db["bot_responses"]["urgensi_high"]
        kat = "urgent_action"
    
    elif intent_terdeteksi:
        template = responses_db["bot_responses"][intent_terdeteksi]
        kat = f"aktivitas_{intent_terdeteksi}"
        
    elif any(word in teks_low for word in ["hallo", "hello", "hi", "hai", "hey", "pagi", "siang", "sore", "malam"]):
        db_waktu = ["pagi", "siang", "sore", "malam"]
        hasil_waktu, skor_waktu = process.extractOne(teks_low, db_waktu)
        waktu_final = hasil_waktu if skor_waktu > 85 else status_waktu
        template = random.choice(responses_db["sapaan"][waktu_final])
        kat = "sapaan_umum"
        
    elif konfirmasi:
        template = responses_db["bot_responses"][f"konfirmasi_{konfirmasi}"]
        kat = f"konfirmasi_{konfirmasi}"
        
    else:
        template = responses_db["bot_responses"]["fallback"]
        kat = "fallback"

    hasil_final = str(template).format(
        nama=nama_user, 
        jam=jam_skrg, 
        nominal="Rp 1.500.000", 
        deadline="15 April 2026"
    )
    
    return hasil_final, kat


def ekstrak_registrasi(teks):
    teks = teks.strip()
    lines = [l.strip() for l in teks.split('\n') if l.strip()]
    
    stop_words_kalimat = ["saya", "ingin", "mau", "daftar",  "akun", "halo", "bantu"]
    
    first_line_words = lines[0].lower().split()
    if any(word in stop_words_kalimat for word in first_line_words) and len(lines) < 2:
        return {"username": None, "nama": None, "kota": None, "is_intent_only": True}

    data = {"username": None, "nama": None, "kota": None, "is_intent_only": False}
    
    label_map = {
        "username": ["username", "user"],
        "nama": ["nama lengkap", "nama"],
        "kota": ["cabang", "kota", "asal"]
    }
    
    found_with_label = False
    for line in lines:
        if ":" in line or "-" in line:
            parts = re.split(r'[:\-]', line, maxsplit=1)
            label_input = parts[0].strip().lower()
            value_input = parts[1].strip()
            
            if value_input:
                for key, synonyms in label_map.items():
                    match, score = process.extractOne(label_input, synonyms, scorer=fuzz.WRatio)
                    if score > 80:
                        data[key] = value_input
                        found_with_label = True

    if not found_with_label:
        if lines[0].lower().split()[0] in ["saya", "mau", "ingin", "halo", "tolong"]:
            data["is_intent_only"] = True
        elif len(lines) >= 3:
            data["username"] = lines[0]
            data["nama"] = lines[1]
            data["kota"] = lines[2]
        else:
            data["is_intent_only"] = True

    return data