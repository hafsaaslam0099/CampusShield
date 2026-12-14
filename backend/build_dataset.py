"""
build_dataset.py - PHASE 1 (Hafsa Aslam): Dataset collection, cleaning, de-duplication.

Creates data/dataset.csv with two columns:  url,label   (label 0 = legitimate, 1 = phishing)

Where the data comes from:
  1. LEGITIMATE: real .edu.pk university domains (data/edu_pk_domains.json) combined with
     typical portal paths, plus popular sites students use every day.
  2. PHISHING: generated with the same tricks real attackers use against universities
     (look-alike spellings, fake portals on free hosting, IP links, 'edu.pk' disguise, '@' trick).
  3. OPTIONAL REAL DATA: put any CSV files in data/external/ with columns url,label
     (for example a PhishTank / OpenPhish export with label=1). They are merged automatically.

Run:  python backend/build_dataset.py
"""
import csv
import json
import random

from config import DATA_DIR, DATASET_PATH, VERIFIED_DOMAINS_PATH
from url_utils import InvalidURL, validate_and_parse

random.seed(42)   # same random choices every run -> reproducible dataset

N_LEGIT = 2000
N_PHISH = 2000

EDU_DOMAINS = json.loads(VERIFIED_DOMAINS_PATH.read_text())
UNI_NAMES = [d.split(".")[0] for d in EDU_DOMAINS]

# ---------------------------------------------------------------- legitimate parts
LEGIT_SUBDOMAINS = ["", "www.", "lms.", "portal.", "admissions.", "cms.", "library.",
                    "students.", "exams.", "jobs.", "seecs.", "ce.", "e-learning.",
                    "online-admissions.", "career-services.", "alumni."]
LEGIT_PATHS = ["", "/", "/admissions", "/admissions/apply-online", "/login", "/student/login",
               "/lms/course/view.php?id=1234", "/news/convocation-2025", "/faculty/computer-science",
               "/downloads/fee-structure-2025.pdf", "/results?semester=fall-2025", "/about-us",
               "/contact", "/events/sports-week", "/research/publications", "/academics/programs/bs-cs",
               "/scholarships/need-based", "/announcements/mid-term-schedule", "/hostel/allotment",
               "/account/forgot-password"]
GENERAL_SITES = ["google.com", "mail.google.com", "classroom.google.com", "docs.google.com",
                 "youtube.com", "en.wikipedia.org", "github.com", "stackoverflow.com", "microsoft.com",
                 "outlook.office.com", "teams.microsoft.com", "zoom.us", "coursera.org", "edx.org",
                 "linkedin.com", "hec.gov.pk", "nadra.gov.pk", "pakistan.gov.pk", "dawn.com",
                 "tribune.com.pk", "daraz.pk", "w3schools.com", "khanacademy.org", "python.org",
                 "kaggle.com", "researchgate.net", "scholar.google.com", "ieee.org", "medium.com",
                 "geeksforgeeks.org", "udemy.com", "canva.com", "drive.google.com", "web.whatsapp.com",
                 # real sites WITH hyphens, so the model does not think "hyphen = phishing"
                 "rust-lang.org", "mercedes-benz.com", "coca-cola.com", "x-rates.com", "t-mobile.com",
                 "the-scientist.com", "e-flux.com", "pre-commit.com", "scikit-learn.org",
                 "learn.microsoft.com", "developer.mozilla.org", "careers.google.com", "pk.indeed.com",
                 "support.apple.com", "docs.python.org", "api.slack.com", "accounts.google.com"]
GENERAL_PATHS = ["", "/", "/search?q=data+structures", "/watch?v=dQw4w9WgXcQ", "/wiki/Phishing",
                 "/settings/profile", "/courses/machine-learning", "/news/2025/11/education", "/help",
                 "/docs/tutorial/index.html", "/login", "/jobs/view/3912", "/questions/11227809",
                 "/c/NzQ2MTE2/a/assignment-3", "/u/0/inbox", "/learn/python-for-everybody",
                 # login-style pages also exist on real sites
                 "/signin", "/account/settings", "/ServiceLogin?continue=mail", "/login?next=/home",
                 "/account/security/update-password", "/verify-email?step=2"]

# ---------------------------------------------------------------- phishing parts
PHISH_TLDS = [".com", ".net", ".org", ".info", ".online", ".site", ".xyz", ".top", ".live",
              ".tk", ".ml", ".com.pk", ".pk", ".co", ".io"]
PHISH_WORDS = ["login", "verify", "secure", "update", "account", "portal", "student", "lms",
               "signin", "fee", "scholarship", "result", "admission", "support", "helpdesk"]
PHISH_PATHS = ["/login.php", "/verify/account", "/student/login.html", "/secure/update-password",
               "/lms/signin.php?session=expired", "/fee-challan/pay-now", "/scholarship/apply?id=88231",
               "/wp-content/uploads/portal/index.html", "/account/confirm?token=a8f3k2x9", "/",
               "/results/check.php", "/webmail/owa/login", "/admission/form?ref=2025&step=1",
               "/hec/laptop-scheme/register", "/update-cnic.php"]
FREE_HOSTS = ["000webhostapp.com", "weebly.com", "wixsite.com", "firebaseapp.com", "web.app",
              "netlify.app", "blogspot.com", "glitch.me", "ngrok-free.app", "vercel.app"]
OTHER_BRANDS = ["paypal", "microsoft", "office365", "google", "hec", "jazzcash", "easypaisa",
                "meezan", "hbl", "outlook", "zoom", "daraz"]


def scheme(https_chance):
    return "https://" if random.random() < https_chance else "http://"


def typo(name):
    """Make a look-alike spelling of a name, e.g. nust -> nusst / nu5t / nsut."""
    i = random.randrange(len(name))
    swaps = {"o": "0", "l": "1", "i": "1", "e": "3", "s": "5", "a": "4"}
    choice = random.randint(0, 4)
    if choice == 0:                                   # double a letter
        return name[:i] + name[i] + name[i:]
    if choice == 1 and len(name) > 3:                 # drop a letter
        return name[:i] + name[i + 1:]
    if choice == 2 and i < len(name) - 1:             # swap two letters
        return name[:i] + name[i + 1] + name[i] + name[i + 2:]
    if choice == 3 and name[i] in swaps:              # letter -> digit
        return name[:i] + swaps[name[i]] + name[i + 1:]
    return name + random.choice(["-edu", "edu", "-pk", "-uni", "-official"])


def make_legit():
    if random.random() < 0.7:   # 70% university links, 30% general sites
        host = random.choice(LEGIT_SUBDOMAINS) + random.choice(EDU_DOMAINS)
        path = random.choice(LEGIT_PATHS)
    else:
        host = random.choice(GENERAL_SITES)
        path = random.choice(GENERAL_PATHS)
    return scheme(0.9) + host + path


def make_phish():
    uni = random.choice(UNI_NAMES)
    edu = random.choice(EDU_DOMAINS)
    w1, w2 = random.sample(PHISH_WORDS, 2)
    tld = random.choice(PHISH_TLDS)
    path = random.choice(PHISH_PATHS)
    trick = random.randint(1, 7)

    if trick == 1:   # look-alike spelling: nusst-edu.com
        host = typo(uni) + random.choice(["", "-edu", "edu", "-pk"]) + tld
    elif trick == 2:  # brand + words: nust-lms-login.com
        host = random.choice([f"{uni}-{w1}", f"{w1}-{uni}-{w2}", f"{uni}{w1}", f"{uni}-{w1}-{w2}"]) + tld
    elif trick == 3:  # edu.pk disguise: lms.nust.edu.pk.secure-login.xyz
        host = f"{random.choice(['lms.', 'portal.', ''])}{edu}.{w1}-{w2}{tld}"
    elif trick == 4:  # raw IP address
        ip = ".".join(str(random.randint(1, 254)) for _ in range(4))
        port = random.choice(["", "", ":8080", ":8000"])
        return scheme(0.2) + ip + port + f"/{uni}" + path
    elif trick == 5:  # free hosting: nust-portal.000webhostapp.com
        host = f"{uni}-{w1}.{random.choice(FREE_HOSTS)}"
    elif trick == 6:  # '@' trick: https://lms.nust.edu.pk@evil.xyz/login
        evil = f"{w1}-{w2}{tld}"
        return scheme(0.6) + f"lms.{edu}@{evil}" + path
    else:            # other brands students trust (banks, HEC, Microsoft)
        brand = random.choice(OTHER_BRANDS)
        host = random.choice([f"{brand}-{w1}-{w2}", f"{w1}.{brand}-{w2}", f"{brand}{w1}"]) + tld
    return scheme(0.55) + host + path


def load_external():
    """Read any extra labelled CSV files from data/external/ (e.g. PhishTank export)."""
    rows = []
    folder = DATA_DIR / "external"
    if folder.exists():
        for csv_file in folder.glob("*.csv"):
            with open(csv_file, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    if row.get("url") and row.get("label") in ("0", "1"):
                        rows.append((row["url"].strip(), int(row["label"])))
            print(f"  merged {csv_file.name}")
    return rows


def main():
    rows = []
    rows += [(make_legit(), 0) for _ in range(N_LEGIT * 3)]
    rows += [(make_phish(), 1) for _ in range(N_PHISH * 3)]
    rows += load_external()

    # ----- cleaning + de-duplication -----
    seen = set()
    clean = {0: [], 1: []}
    for url, label in rows:
        try:
            parts = validate_and_parse(url)       # drop malformed URLs
        except InvalidURL:
            continue
        key = parts["url"].lower().rstrip("/")
        if key in seen:                           # drop duplicates
            continue
        seen.add(key)
        clean[label].append(parts["url"])

    legit = clean[0][:N_LEGIT]
    phish = clean[1][:N_PHISH]
    data = [(u, 0) for u in legit] + [(u, 1) for u in phish]
    random.shuffle(data)

    DATA_DIR.mkdir(exist_ok=True)
    with open(DATASET_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["url", "label"])
        writer.writerows(data)

    print(f"Saved {len(data)} URLs to {DATASET_PATH}")
    print(f"  legitimate: {len(legit)}   phishing: {len(phish)}")


if __name__ == "__main__":
    main()
