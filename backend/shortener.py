"""
shortener.py - Pipeline step 2: URL shortener detection + pre-resolution.

If a link uses a shortener (bit.ly, tinyurl ...), we first find out where it
REALLY goes, and the real destination is what gets analysed.

Safety choices:
  * We send HEAD requests (no page content is downloaded).
  * We follow redirects one hop at a time and record every hop.
  * We STOP as soon as the next hop is not a shortener, so CampusShield never
    visits the (possibly malicious) final website itself - it only reads its address.
"""
import json
from urllib.parse import urljoin

import requests

from config import SHORTENERS_PATH
from url_utils import InvalidURL, validate_and_parse

SHORTENER_DOMAINS = set(json.loads(SHORTENERS_PATH.read_text()))
REDIRECT_CODES = (301, 302, 303, 307, 308)
HEADERS = {"User-Agent": "CampusShield/1.0 (link safety checker)"}


def is_shortener(host):
    return host.removeprefix("www.") in SHORTENER_DOMAINS


def ask_for_redirect(url, timeout):
    """Ask the shortener where it points. Returns the 'Location' header or None."""
    response = requests.head(url, allow_redirects=False, timeout=timeout, headers=HEADERS)
    if response.status_code in (400, 403, 405):   # some shorteners refuse HEAD -> try GET
        response = requests.get(url, allow_redirects=False, timeout=timeout,
                                headers=HEADERS, stream=True)
        response.close()                           # do not download the body
    if response.status_code in REDIRECT_CODES:
        return response.headers.get("Location")
    return None


def resolve(url, max_hops=8, timeout=5):
    chain = [url]
    current = url
    for _ in range(max_hops):
        try:
            location = ask_for_redirect(current, timeout)
        except requests.RequestException:
            return {"chain": chain, "final_url": current, "resolved": False,
                    "error": "Could not reach the shortener service to find the real destination."}
        if not location:
            break                                  # no more redirects

        next_url = urljoin(current, location)      # handles relative redirects
        chain.append(next_url)
        current = next_url

        try:
            next_host = validate_and_parse(next_url)["host"]
        except InvalidURL:
            return {"chain": chain, "final_url": current, "resolved": False,
                    "error": "The shortener points to something that is not a normal web link."}
        if not is_shortener(next_host):
            break                                  # we found the real destination - stop here

    resolved = len(chain) > 1
    return {"chain": chain, "final_url": current, "resolved": resolved,
            "error": None if resolved else "The shortener did not reveal a destination."}
