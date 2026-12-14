"""
check_url.py - Check URLs from the command line (handy for testing and the demo).

Run:  python backend/check_url.py https://lms.nust.edu.pk/login  http://nusst-edu.com/login.php
"""
import sys

from detector import analyze_url
from url_utils import InvalidURL


def show(url):
    print("=" * 70)
    print("URL:", url)
    try:
        r = analyze_url(url)
    except InvalidURL as e:
        print("  REJECTED:", e)
        return
    if r["shortener"]["is_shortener"]:
        print("  Shortener chain:", " -> ".join(r["shortener"]["chain"]))
    print(f"  Host:   {r['host']}   (verified university: {r['is_verified_domain']})")
    print(f"  Result: {r['risk_label']}   score {r['risk_score']}/100   (ML probability {r['model_probability']})")
    for reason in r["reasons"]:
        print(f"    [{reason['points']:+d}] {reason['text']}")
    print("  Next step:", r["next_step"])


if __name__ == "__main__":
    urls = sys.argv[1:] or [
        "https://lms.nust.edu.pk/login",
        "https://www.comsats.edu.pk/admissions",
        "http://nusst-edu.com/student/login.php",
        "https://lms.nust.edu.pk.secure-login.xyz/verify",
        "http://192.168.10.5:8080/comsats/login.php",
        "https://comsats-portal.000webhostapp.com/login",
        "https://github.com",
        "javascript:alert(1)",
    ]
    for u in urls:
        show(u)
