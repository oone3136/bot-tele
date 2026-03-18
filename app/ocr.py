from flask import Flask, request, jsonify
import easyocr
import cv2
import numpy as np
import re

app = Flask(__name__)

reader = easyocr.Reader(['id', 'en']) 

def hitung_blur(image):
    
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return cv2.Laplacian(gray, cv2.CV_64F).var()

@app.route('/scan-invoice', methods=['POST'])
def scan_invoice():
    file = request.files['image']
 
    img_array = np.frombuffer(file.read(), np.uint8)
    img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

    skor_tajam = hitung_blur(img)
    if skor_tajam < 100: 
        return jsonify({"status": "error", "message": "Gambar terlalu blur/tidak jelas"}), 400

    h, w, _ = img.shape
    if h < 200 or w < 200:
        return jsonify({"status": "error", "message": "Ini kemungkinan stiker atau resolusi terlalu rendah"}), 400

    results = reader.readtext(img, detail=0)
    full_text = " ".join(results)

    nominal_matches = re.findall(r'(?:Rp|Total|Tagihan)\s?[:\s]*([\d\.,]+)', full_text, re.I)
    
    nominal_bersih = []
    for n in nominal_matches:
        cleaned = re.sub(r'[^\d]', '', n)
        if cleaned: nominal_bersih.append(int(cleaned))
    
    total_nominal = max(nominal_bersih) if nominal_bersih else 0

    return jsonify({
        "status": "success",
        "is_invoice": "invoice" in full_text.lower() or "tagihan" in full_text.lower(),
        "total_nominal": total_nominal,
        "raw_text": full_text,
        "sharpness_score": skor_tajam
    })

if __name__ == '__main__':
    app.run(port=5000)