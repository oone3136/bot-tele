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
                    match, score = process.extractOne(label_input, synonyms, scorer=fuzz.WRATIO)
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