from fastapi import APIRouter, File, UploadFile
import easyocr
import cv2
import numpy as np
import re
import gc

router = APIRouter()

# Inisialisasi reader (CPU mode sesuai preferensi Anda)
reader = easyocr.Reader(['id', 'en'], gpu=False)

def sophisticated_clean_amount(text):
    """
    Membersihkan string angka dari berbagai format (Rp 65.000, IDR 65,000.00, dll)
    """
    if not text:
        return 0
    
    # 1. Hapus simbol mata uang, spasi, dan karakter non-penting
    text = re.sub(r'rp|idr|total|amount|nominal|\s', '', text.lower())
    
    # 2. Handling Desimal (Contoh: 65.000,00 atau 65,000.00)
    # Jika ada dua jenis pemisah (titik dan koma), kita buang bagian desimalnya
    if (',' in text and '.' in text):
        # Cari pemisah terakhir (biasanya desimal)
        text = re.split(r'[\.,][^0-9]*$', text)[0]
    
    # 3. Jika hanya ada satu pemisah dan itu di 2 digit terakhir (misal: 50000.00)
    elif len(re.findall(r'[\.,]\d{2}$', text)) > 0:
        text = text[:-3]

    # 4. Ambil semua angka yang tersisa
    nums = re.findall(r'\d+', text)
    final_str = ''.join(nums)
    
    return int(final_str) if final_str else 0

@router.post("/scan-invoice")
async def scan_document(image: UploadFile = File(...)):
    img = None
    try:
        contents = await image.read()
        img_array = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

        # 1. Pre-processing sederhana untuk ketajaman
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # Auto-resize jika gambar terlalu besar (untuk hemat RAM CPU)
        height, width = img.shape[:2]
        if max(height, width) > 1600:
            scaling = 1600 / max(height, width)
            img = cv2.resize(img, None, fx=scaling, fy=scaling, interpolation=cv2.INTER_AREA)

        # 2. OCR Extraction
        results = reader.readtext(img, detail=0)
        full_text = " ".join(results)
        full_text_clean = full_text.lower().replace('o', '0').replace('b', '6').replace('i', '1')

        # --- LOGIKA EKSTRAKSI MULTI-BANK ---

        # A. Provider Detection
        banks = ["bca", "mandiri", "bni", "bri", "cimb", "permata", "danamon", "bsi", "gopay", "ovo", "dana", "shopeepay"]
        detected_provider = next((b.upper() for b in banks if b in full_text_clean), "UNKNOWN")

        # B. Method Detection
        payment_method = "TRANSFER"
        if any(x in full_text_clean for x in ["virtual account", "no. va", "va:"]):
            payment_method = "VIRTUAL ACCOUNT"
        elif "qris" in full_text_clean:
            payment_method = "QRIS"

        # C. Amount Extraction (Multi-Pattern)
        # Mencari angka yang berdekatan dengan keyword atau angka mandiri format ribuan
        patterns = [
            r'(?:total|amount|nominal|jumlah|bayar|idr|rp)\s*[:\.]?\s*([\d\.,]{4,})', # Keyword + Angka
            r'([\d\.,]{4,})\s*(?:berhasil|sukses|success|settled)' # Angka + Status
        ]
        
        found_amounts = []
        for pattern in patterns:
            matches = re.findall(pattern, full_text_clean)
            for m in matches:
                val = sophisticated_clean_amount(m)
                if 500 < val < 1000000000: # Range wajar 500 perak s/d 1 Miliar
                    found_amounts.append(val)
        
        # Fallback: Jika tidak ada keyword, cari angka format ribuan (titik/koma) di seluruh teks
        if not found_amounts:
            # Mencari angka yang punya minimal 1 pemisah ribuan (titik/koma)
            standalone = re.findall(r'\b\d{1,3}(?:[\.,]\d{3})+\b', full_text_clean)
            for s in standalone:
                val = sophisticated_clean_amount(s)
                if val > 1000:
                    found_amounts.append(val)

        # Logika: Ambil angka TERBESAR (karena total bayar biasanya angka tertinggi di struk)
        final_amount = max(found_amounts) if found_amounts else 0

        return {
            "status": "success",
            "doc_type": "PAYMENT_RECEIPT" if final_amount > 0 else "UNKNOWN",
            "is_clear": bool(sharpness > 35),
            "extracted_data": {
                "provider": detected_provider,
                "method": payment_method,
                "amount": final_amount,
                "raw_text_preview": full_text[:300]
            }
        }

    finally:
        if img is not None:
            del img
        gc.collect()