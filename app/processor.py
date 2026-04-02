from datetime import datetime
from thefuzz import process, fuzz
import re

def dapatkan_salam_waktu():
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
    _, skor_salam = process.extractOne(teks_low, salam_religi)
    if skor_salam > 80:
        return "Wa'alaikumussalam"

    db_waktu = ["pagi", "siang", "sore", "malam"]
    hasil_waktu, skor_waktu = process.extractOne(teks_low, db_waktu)
    if skor_waktu > 85:
        return f"Selamat {hasil_waktu.capitalize()}"

    db_umum = ["hallo", "hello", "hi", "hai", "hey"]
    hasil_umum, skor_umum = process.extractOne(teks_low, db_umum)
    
    if skor_umum > 80:
        salam_jam = dapatkan_salam_waktu()
        return f"{hasil_umum.capitalize()}"
    
    return "maaf"


def ekstrak_registrasi(teks):
    teks = teks.strip()
    lines = [l.strip() for l in teks.split('\n') if l.strip()]
    
    data = {"username": None, "nama": None, "kota": None, "is_intent_only": False}
    
    label_map = {
        "username": ["username", "user", "id"],
        "nama": ["nama lengkap", "nama", "name"],
        "kota": ["cabang", "kota", "asal", "lokasi"]
    }

    found_labels = []

    for line in lines:
        if ":" in line or "-" in line:
            parts = re.split(r'[:\-]', line, maxsplit=1)
            label_input = parts[0].strip().lower()
            value_input = parts[1].strip() if len(parts) > 1 else ""

            if value_input:
                for key, synonyms in label_map.items():
                    match, score = process.extractOne(label_input, synonyms, scorer=fuzz.WRATIO)
                    
                    if score > 70: 
                        data[key] = value_input
                        found_labels.append(key)

    if not found_labels and len(lines) >= 3:
        stop_words = ["saya", "ingin", "mau", "daftar", "registrasi", "halo"]
        if not any(sw in lines[0].lower() for sw in stop_words):
            data["username"] = lines[0]
            data["nama"] = lines[1]
            data["kota"] = lines[2]
        else:
            data["is_intent_only"] = True
            
    elif not any([data["username"], data["nama"], data["kota"]]):
        if any(k in teks.lower() for k in ["regis", "daftar", "akun"]):
            data["is_intent_only"] = True

    return data
