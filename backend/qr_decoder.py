"""
qr_decoder.py - PHASE 3 (Muhammad Ahmad): OpenCV QR-code decoding.

decode_qr(image_bytes) returns the text stored inside the QR code,
or raises QRError with a friendly message.
"""
import cv2
import numpy as np

from config import MAX_UPLOAD_BYTES

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "bmp", "webp"}


class QRError(ValueError):
    pass


def decode_qr(image_bytes):
    if not image_bytes:
        raise QRError("The uploaded file is empty.")
    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise QRError("The image is too large (max 5 MB).")

    # Turn the raw bytes into an OpenCV image. Returns None if it is not a real image.
    image = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise QRError("This file is not a supported image (use PNG, JPG, BMP or WEBP).")

    detector = cv2.QRCodeDetector()
    text, _, _ = detector.detectAndDecode(image)

    if not text:
        # Second try: grayscale + enlarge helps with small or low-contrast QR codes
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        bigger = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        text, _, _ = detector.detectAndDecode(bigger)

    if not text:
        raise QRError("No readable QR code was found in the image.")
    return text.strip()
