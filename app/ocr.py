from fastapi import APIRouter, File, UploadFile
import easyocr
import cv2
import numpy as np
import re
from thefuzz import process
import gc

router = APIRouter()

MODEL_DIR = '/code/model_ocr'

reader = easyocr.Reader(['id', 'en'], gpu=False)

def clean_number(text):
    """Membersihkan teks menjadi angka saja (untuk nominal)"""
    return int(re.sub(r'[^\d]', '', text)) if re.sub(r'[^\d]', '', text) else 0

@router.post("/scan-invoice")
async def scan_document(image: UploadFile = File(...)):
    img = None
    try:
    
        contents = await image.read()
        img_array = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        height, width = img.shape[:2]
        max_dimension = 1200

        if width > max_dimension or height > max_dimension:
            if width > height:
                scaling_factor = max_dimension / width
            else:
                scaling_factor = max_dimension / height

        img = cv2.resize(img, None, fx=scaling_factor, fy=scaling_factor, interpolation=cv2.INTER_AREA)
        
        results = reader.readtext(img, detail=0)
        full_text = "\n".join(results)
        full_text_lower = full_text.lower()

        
        invoice_match = re.search(r'204\.[\d\./]+', full_text)
        no_invoice = invoice_match.group(0) if invoice_match else None

        
        ref_match = re.search(r'(?:Reference No\.|Nomor VA|Ref)\s?[:\s]*([\w\d]+)', full_text, re.I)
        no_ref = ref_match.group(1) if ref_match else None

        
        nominal_matches = re.findall(r'(?:IDR|Rp|Total|Amount)\s?[:\s]*([\d\.,]+)', full_text, re.I)
        
        nominal_list = []
        for n in nominal_matches:
            
            base_val = n.split('.')[0] if '.' in n and len(n.split('.')[-1]) == 2 else n
            nominal_list.append(clean_number(base_val))
        
        total_nominal = max(nominal_list) if nominal_list else 0

        doc_type = "unknown"
        if "transfer" in full_text_lower or "successful" in full_text_lower:
            doc_type = "payment_receipt"
        elif no_invoice or "tagihan" in full_text_lower:
            doc_type = "invoice"

        return {
            "status": "success",
            "doc_type": str(doc_type),
            "sharpness_score": float(sharpness),
            "is_clear": bool(sharpness > 50),
            "data": {
                "no_invoice": no_invoice,
                "reference_no": no_ref,
                "total_nominal": int(total_nominal),
                "beneficiary": "ASURANSI JASA INDONESIA" if "jasa indone" in full_text_lower else None
            },
        }
    finally:
        if img is not None:
         del img
    gc.collect() 
    print("[DEBUG] RAM cleaned, Reader preserved.")