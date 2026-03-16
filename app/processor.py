from datetime import datetime
from fuzzywuzzy import process
from thefuzz import process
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
    
    # 1. Salam Religi (Prioritas Utama)
    salam_religi = ["assalamualaikum", "assalamu'alaikum", "asalamualikum", "ass", "salam"]
    _, skor_salam = process.extractOne(teks_low, salam_religi)
    if skor_salam > 80:
        return "Wa'alaikumussalam"

    # 2. Cek Sapaan Waktu (Pagi, Siang, Sore, Malam)
    # Jika user bilang "Pagi", kita balas "Selamat Pagi"
    db_waktu = ["pagi", "siang", "sore", "malam"]
    hasil_waktu, skor_waktu = process.extractOne(teks_low, db_waktu)
    if skor_waktu > 85:
        return f"Selamat {hasil_waktu.capitalize()}"

    # 3. Cek Sapaan Umum (Hallo, Hi, Hai, Hey)
    # Jika user bilang "Hi", kita balas "Hi" juga + salam waktu
    db_umum = ["hallo", "hello", "hi", "hai", "hey"]
    hasil_umum, skor_umum = process.extractOne(teks_low, db_umum)
    
    if skor_umum > 80:
        salam_jam = dapatkan_salam_waktu()
        # Logika: Balas sesuai sapaan user + Selamat [Waktu]
        return f"{hasil_umum.capitalize()}! Selamat {salam_jam}"
    
    return "maaf"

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

# if __name__ == "__main__":
#     print("--- Running Quick Test ---")
    
#     print(f"User: hi    -> Bot: {sapaan_cerdas('hi')}")
#     print(f"User: hallo -> Bot: {sapaan_cerdas('hallo')}")
    
#     print(f"User: Pagi  -> Bot: {sapaan_cerdas('Pagi')}")
#     print(f"User: Sore  -> Bot: {sapaan_cerdas('Sore')}")
    
#     print(f"User: haii  -> Bot: {sapaan_cerdas('haii')}")
#     print(f"User: siaang -> Bot: {sapaan_cerdas('siaang')}")
    
#     print(f"User: ass   -> Bot: {sapaan_cerdas('ass')}")
    
#     print("--------------------------")

