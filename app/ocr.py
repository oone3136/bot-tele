from fastapi import APIRouter, File, UploadFile
import easyocr
import cv2
import numpy as np
import re
from thefuzz import process
import gc

router = APIRouter()

# Inisialisasi reader (Global agar tidak reload setiap request)
reader = easyocr.Reader(['id', 'en'], gpu=False)

def clean_number(text):
    """Ekstraksi angka saja untuk nominal"""
    # Menghapus titik ribuan dan koma desimal jika ada di akhir
    nums = re.findall(r'\d+', text.split(',')[0].replace('.', ''))
    return int(''.join(nums)) if nums else 0

@router.post("/scan-invoice")
async def scan_document(image: UploadFile = File(...)):
    img = None
    try:
        contents = await image.read()
        img_array = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

        # 1. Image Pre-processing (Resize & Grayscale)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        height, width = img.shape[:2]
        if max(height, width) > 1500:
            scaling = 1500 / max(height, width)
            img = cv2.resize(img, None, fx=scaling, fy=scaling, interpolation=cv2.INTER_AREA)

        # 2. OCR Extraction
        results = reader.readtext(img, detail=0)
        full_text = " ".join(results)
        full_text_lower = full_text.lower()

        # --- LOGIKA EKSTRAKSI FLEKSIBEL ---

        # A. Deteksi Bank / Platform (E-wallet)
        banks = ["bca", "mandiri", "bni", "bri", "cimb", "permata", "danamon", "bsi", "gopay", "ovo", "dana", "shopeepay"]
        detected_provider = next((b.upper() for b in banks if b in full_text_lower), "UNKNOWN")

        # B. Deteksi Metode (Transfer vs VA vs QRIS)
        payment_method = "TRANSFER"
        if any(x in full_text_lower for x in ["virtual account", "no. va", "va:"]):
            payment_method = "VIRTUAL ACCOUNT"
        elif "qris" in full_text_lower:
            payment_method = "QRIS"

        # C. Ekstraksi Nominal (Mencari angka setelah keyword uang)
        # Regex ini mencari pola angka setelah Rp, IDR, atau kata Total/Amount/Nominal
        amount_patterns = [
            r'(?:rp|idr|total|amount|nominal|jumlah|bayar)\s?[:\.]?\s*([\d\.,]{4,})',
            r'([\d\.,]{4,})\s?(?:rp|idr|berhasil|sukses)'
        ]
        
        found_amounts = []
        for pattern in amount_patterns:
            matches = re.findall(pattern, full_text_lower)
            for m in matches:
                val = clean_number(m)
                if val > 500: # Filter noise (angka kecil biasanya bukan nominal bayar)
                    found_amounts.append(val)
        
        # Ambil angka terbesar (biasanya Total Bayar adalah angka terbesar di struk)
        final_amount = max(found_amounts) if found_amounts else 0

        # D. Deteksi Tipe Dokumen
        doc_type = "UNKNOWN"
        if any(x in full_text_lower for x in ["berhasil", "sukses", "success", "receipt", "struk"]):
            doc_type = "PAYMENT_RECEIPT"
        elif any(x in full_text_lower for x in ["tagihan", "invoice", "billing"]):
            doc_type = "INVOICE"

        return {
            "status": "success",
            "doc_type": doc_type,
            "is_clear": bool(sharpness > 40),
            "extracted_data": {
                "provider": detected_provider,
                "method": payment_method,
                "amount": final_amount,
                "raw_text_preview": full_text[:200] # Untuk debugging
            }
        }

    finally:
        if img is not None:
            del img
        gc.collect()