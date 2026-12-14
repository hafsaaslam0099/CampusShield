"""
url_utils.py - Pipeline steps 1 and 3: Input validation + URL preparation.

validate_and_parse(url) either raises InvalidURL (with a friendly message)
or returns a dictionary with the cleaned-up parts of the URL.
"""
import ipaddress
import re
from urllib.parse import urlsplit

from config import MAX_URL_LENGTH


class InvalidURL(ValueError):
    """Raised when the input is not a usable http(s) URL."""


# Second-level labels used under .pk, e.g. nust.EDU.pk, daraz.COM.pk
PK_SECOND_LEVEL = {"edu", "com", "gov", "org", "net", "ac", "web", "biz", "fam"}


def registered_domain(host):
    """
    Return the part of the host that someone actually registers.
      lms.nust.edu.pk      -> nust.edu.pk
      login.evil-site.com  -> evil-site.com
    (Simple rule: 3 labels for xx.edu.pk style domains, otherwise 2 labels.)
    """
    if is_ip(host):
        return host
    labels = host.split(".")
    if len(labels) >= 3 and labels[-1] == "pk" and labels[-2] in PK_SECOND_LEVEL:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def is_ip(host):
    """True if the host is an IP address like 192.168.1.5 instead of a name."""
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def validate_and_parse(raw_url):
    # ---------- Step 1: input validation ----------
    if not isinstance(raw_url, str):
        raise InvalidURL("The URL must be text.")
    url = raw_url.strip()
    if not url:
        raise InvalidURL("The URL is empty.")
    if len(url) > MAX_URL_LENGTH:
        raise InvalidURL(f"The URL is too long (more than {MAX_URL_LENGTH} characters).")
    if any(ch.isspace() for ch in url):
        raise InvalidURL("The URL must not contain spaces.")

    # If the user typed "nust.edu.pk" without http://, add it for them.
    # But "javascript:..." or "mailto:..." are other schemes and must be rejected.
    if "://" not in url:
        looks_like_other_scheme = re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:(?!\d)", url)
        if looks_like_other_scheme:
            raise InvalidURL("Only http:// and https:// links are supported.")
        url = "http://" + url

    try:
        parts = urlsplit(url)
        port = parts.port          # raises ValueError for a bad port like :abc
    except ValueError:
        raise InvalidURL("The URL could not be read (malformed).")

    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        raise InvalidURL("Only http:// and https:// links are supported.")

    host = (parts.hostname or "").rstrip(".")   # hostname is already lower-case
    if not host or ".." in host:
        raise InvalidURL("The URL has no valid host name.")

    # ---------- Step 3: URL preparation ----------
    # Unicode host names (e.g. with Cyrillic letters) are converted to punycode
    # (xn--...) so that look-alike characters become visible to the rules.
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError:
        if not host.isascii():
            raise InvalidURL("The host name contains invalid characters.")

    # Keep the original URL meaning; only the scheme is lower-cased.
    normalized_url = scheme + url[len(parts.scheme):]

    return {
        "url": normalized_url,
        "scheme": scheme,
        "host": host,
        "port": port,
        "path": parts.path or "/",
        "query": parts.query,
        "has_userinfo": parts.username is not None,   # the "user@host" trick
        "is_ip": is_ip(host),
        "registered_domain": registered_domain(host),
    }
