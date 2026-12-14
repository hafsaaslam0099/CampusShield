"""
features.py - Pipeline step 4: Feature extraction.

Turns a parsed URL into a list of numbers that the machine-learning model
can understand. The SAME function is used for training and for live checks.
"""

# Words that phishing links often use to create urgency or look official
SUSPICIOUS_WORDS = [
    "login", "signin", "sign-in", "verify", "verification", "update", "secure",
    "account", "password", "confirm", "suspend", "unlock", "webscr", "banking",
    "bonus", "free", "prize", "winner", "urgent", "reset", "wallet", "invoice",
]

# Top-level domains that are cheap/free and often abused
RISKY_TLDS = {"tk", "ml", "ga", "cf", "gq", "xyz", "top", "zip", "click",
              "online", "site", "live", "icu", "buzz", "rest", "info"}

SPECIAL_CHARS = "@-_~%=&?!*+$"

# The order of this list = the order of numbers in the feature vector
FEATURE_NAMES = [
    "url_length",            # total characters in the URL
    "host_length",           # characters in the host name
    "path_length",           # characters in the path
    "num_digits",            # how many 0-9 digits
    "digit_ratio",           # digits / url length
    "num_subdomains",        # e.g. a.b.nust.edu.pk -> 2
    "num_hyphens_host",      # '-' in the host name
    "num_special_chars",     # count of @ - _ ~ % = & ? ! * + $
    "has_ip_host",           # 1 if host is an IP address
    "has_at_symbol",         # 1 if '@' appears in the URL
    "uses_https",            # 1 if https
    "num_suspicious_words",  # count of words from SUSPICIOUS_WORDS
    "path_depth",            # number of '/' folders
    "num_query_params",      # number of ?a=1&b=2 parameters
    "is_edu_pk",             # 1 if host ends with .edu.pk
    "edu_pk_misplaced",      # 1 if 'edu.pk' appears but host does NOT end with it
    "has_punycode",          # 1 if host contains xn-- (look-alike letters)
    "has_custom_port",       # 1 if a port like :8080 is used
    "risky_tld",             # 1 if the TLD is in RISKY_TLDS
]


def count_suspicious_words(text):
    text = text.lower()
    return sum(1 for word in SUSPICIOUS_WORDS if word in text)


def extract_features(parts):
    """parts = the dictionary returned by url_utils.validate_and_parse()"""
    url = parts["url"]
    host = parts["host"]
    path = parts["path"]

    host_labels = host.split(".")
    domain_labels = parts["registered_domain"].split(".")
    num_subdomains = 0 if parts["is_ip"] else max(len(host_labels) - len(domain_labels), 0)
    num_digits = sum(ch.isdigit() for ch in url)
    tld = host_labels[-1]

    values = {
        "url_length": len(url),
        "host_length": len(host),
        "path_length": len(path),
        "num_digits": num_digits,
        "digit_ratio": round(num_digits / len(url), 4),
        "num_subdomains": num_subdomains,
        "num_hyphens_host": host.count("-"),
        "num_special_chars": sum(url.count(ch) for ch in SPECIAL_CHARS),
        "has_ip_host": int(parts["is_ip"]),
        "has_at_symbol": int("@" in url),
        "uses_https": int(parts["scheme"] == "https"),
        "num_suspicious_words": count_suspicious_words(url),
        "path_depth": len([p for p in path.split("/") if p]),
        "num_query_params": len([q for q in parts["query"].split("&") if q]),
        "is_edu_pk": int(host.endswith(".edu.pk")),
        "edu_pk_misplaced": int("edu.pk" in url.lower() and not host.endswith(".edu.pk")),
        "has_punycode": int("xn--" in host),
        "has_custom_port": int(parts["port"] not in (None, 80, 443)),
        "risky_tld": int(tld in RISKY_TLDS),
    }
    return [values[name] for name in FEATURE_NAMES]


def features_as_dict(parts):
    """Same features, but with names - nice for showing in the portal."""
    return dict(zip(FEATURE_NAMES, extract_features(parts)))
