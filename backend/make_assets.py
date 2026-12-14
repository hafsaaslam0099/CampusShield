"""
make_assets.py - Creates (1) the extension icons and (2) sample QR-code images for testing/demo.

Run:  python backend/make_assets.py
"""
import cv2
import numpy as np

from config import BASE_DIR, DATA_DIR

ICON_DIR = BASE_DIR / "extension" / "icons"
QR_DIR = DATA_DIR / "sample_qr"

SAMPLE_QR_CODES = {
    "safe_nust_lms.png": "https://lms.nust.edu.pk/login",
    "phish_fake_portal.png": "http://nust-lms-login.xyz/student/verify.php",
    "phish_edu_disguise.png": "https://portal.comsats.edu.pk.secure-update.online/login",
    "shortened_link.png": "https://bit.ly/3example",
    "not_a_link_wifi.png": "WIFI:S:CampusWiFi;T:WPA;P:secret123;;",
}


def make_icon(size):
    """A blue rounded square with a white shield shape."""
    img = np.zeros((size, size, 4), dtype=np.uint8)           # transparent background
    blue = (175, 64, 30, 255)                                    # BGR + alpha for #1e40af
    cv2.rectangle(img, (0, 0), (size - 1, size - 1), blue, -1)
    s = size / 16
    shield = np.array([[8, 2], [13, 4], [12, 10], [8, 14], [4, 10], [3, 4]]) * s
    cv2.fillPoly(img, [shield.astype(np.int32)], (255, 255, 255, 255), lineType=cv2.LINE_AA)
    return img


def make_qr(text):
    encoder = cv2.QRCodeEncoder.create()
    qr = encoder.encode(text)
    qr = cv2.resize(qr, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    return cv2.copyMakeBorder(qr, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)


if __name__ == "__main__":
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    for size in (16, 48, 128):
        cv2.imwrite(str(ICON_DIR / f"icon{size}.png"), make_icon(size))
    print(f"Icons saved to {ICON_DIR}")

    QR_DIR.mkdir(parents=True, exist_ok=True)
    for filename, text in SAMPLE_QR_CODES.items():
        cv2.imwrite(str(QR_DIR / filename), make_qr(text))
    print(f"Sample QR codes saved to {QR_DIR}")
