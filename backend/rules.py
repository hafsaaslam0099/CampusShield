"""
rules.py - Pipeline step 5 (rule part): transparent security rules.

Each rule that fires adds a human-readable reason and some "points".
Positive points = more suspicious, negative points = more trustworthy.
Because every reason is written in plain English, the user can see WHY
a link was flagged (this is the "transparent" part of the project).
"""
from features import RISKY_TLDS, count_suspicious_words

FREE_HOSTING = ["000webhostapp.com", "weebly.com", "wixsite.com", "firebaseapp.com",
                "web.app", "netlify.app", "blogspot.com", "glitch.me", "ngrok-free.app",
                "ngrok.io", "pages.dev", "vercel.app", "herokuapp.com", "godaddysites.com"]

CAMPUS_WORDS = ["edu", "lms", "portal", "student", "campus", "uni", "admission", "exam",
                "result", "fee", "scholarship", "login", "signin"]


def edit_distance(a, b):
    """Levenshtein distance: how many single-letter edits turn a into b."""
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            current.append(min(previous[j] + 1,          # delete
                               current[j - 1] + 1,       # insert
                               previous[j - 1] + cost))  # replace
        previous = current
    return previous[-1]


def university_names(verified_domains):
    """nust.edu.pk -> 'nust'. Very short names (pu, nu, au) are skipped to avoid false alarms."""
    return {d.split(".")[0] for d in verified_domains if len(d.split(".")[0]) >= 3}


def check_rules(parts, verified_domains, trusted_domains=()):
    """Return a list of {"text": ..., "points": ...} reasons."""
    reasons = []

    def add(text, points):
        reasons.append({"text": text, "points": points})

    url = parts["url"]
    host = parts["host"]
    domain = parts["registered_domain"]
    is_verified = domain in verified_domains
    is_trusted = domain in trusted_domains

    # --- Trust signals --------------------------------------------------
    if is_verified:
        add(f"'{domain}' is on the verified university-domain list.", -30)
    elif is_trusted:
        add(f"'{domain}' is a well-known trusted service.", -30)
        is_verified = True    # treat like verified for the checks below

    # --- University impersonation ---------------------------------------
    if not is_verified and not parts["is_ip"]:
        host_words = host.replace("-", ".").split(".")
        names = university_names(verified_domains)

        # 1) Look-alike spelling of a real university (nusst.edu.pk, nusst-edu.com, c0msats.com)
        lookalike = None
        for real in verified_domains:
            if 0 < edit_distance(domain, real) <= 2:
                lookalike = real
                break
        # Word-level check only when the link also looks "campus related", otherwise normal
        # words like 'rust' or 'wiki' would be mistaken for 'nust' or 'giki'.
        campus_context = any(w in url.lower() for w in CAMPUS_WORDS)
        if lookalike is None and campus_context:
            for word in host_words:
                if word in CAMPUS_WORDS:      # 'lms' is a generic word, not a misspelling of 'lums'
                    continue
                for name in names:
                    if len(name) >= 4 and edit_distance(word, name) == 1:
                        lookalike = name
                        break
                if lookalike:
                    break
        if lookalike:
            add(f"'{host}' looks like a misspelling of the real university '{lookalike}'.", 40)

        # 2) University name used inside a different domain (nust-portal.com)
        for name in names:
            if name in host_words:
                add(f"Uses the university name '{name}' but is NOT an official {name} domain.", 35)
                break

        # 3) "edu.pk" placed in the wrong spot (lms.nust.edu.pk.secure-login.com)
        if "edu.pk" in url.lower() and not host.endswith(".edu.pk"):
            add("Contains 'edu.pk' but the real domain is something else (disguise trick).", 35)
        elif host.endswith(".edu.pk"):
            add(f"'{domain}' ends in .edu.pk but is not on the verified university list.", 15)

    # --- Classic phishing URL patterns ------------------------------------
    if parts["is_ip"]:
        add("Uses a raw IP address instead of a domain name.", 30)
    if parts["has_userinfo"] or "@" in host:
        add("Contains an '@' trick: the browser ignores everything before '@'.", 30)
    if "xn--" in host:
        add("Host uses punycode (xn--) which can hide look-alike letters.", 25)
    if any(host == fh or host.endswith("." + fh) for fh in FREE_HOSTING):
        add("Hosted on a free website builder, which official portals do not use.", 20)
    if host.split(".")[-1] in RISKY_TLDS:
        add(f"Uses the '.{host.split('.')[-1]}' ending, which is often abused by scammers.", 15)
    if parts["port"] not in (None, 80, 443):
        add(f"Uses an unusual port ({parts['port']}).", 10)

    num_sub = len(host.split(".")) - len(domain.split("."))
    if not parts["is_ip"] and num_sub >= 3:
        add(f"Has many sub-domains ({num_sub}), often used to hide the real domain.", 15)
    if host.count("-") >= 3:
        add("Host name contains many hyphens.", 10)
    if len(url) > 100:
        add(f"The URL is very long ({len(url)} characters).", 10)

    words = count_suspicious_words(url)
    if words >= 2:
        add(f"Contains {words} urgency/login words (e.g. login, verify, update).", 15)
    elif words == 1 and not is_verified:
        add("Contains a login/urgency word.", 5)

    if parts["scheme"] == "http":
        add("Not encrypted (http instead of https).", 10)

    return reasons
