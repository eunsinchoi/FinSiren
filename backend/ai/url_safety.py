import ipaddress
import os
import re
from urllib.parse import urlsplit, urlunsplit

import requests

_LOOKUP_URL = "https://safebrowsing.googleapis.com/v4/threatMatches:find"
_SHORTENERS = {"bit.ly", "cutt.ly", "han.gl", "is.gd", "me2.do", "rebrand.ly", "t.co", "tinyurl.com", "url.kr"}
_URL = re.compile(
    r"(?<![\w@.])(?:https?://[^\s<>\"']+|"
    r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:[a-z]{2,24}|[0-9]{1,3}(?=[:/]))"
    r"(?::[0-9]{1,5})?(?:[/?#][^\s<>\"']*)?)(?![\w.-])",
    re.IGNORECASE,
)
_TRAILING = ".,;:!?)]}〉》。，…"
_THREAT_TYPES = ("SOCIAL_ENGINEERING", "MALWARE", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION")


def redact_urls(text):
    return _URL.sub("[링크]", text)


def extract_links(text):
    links = {}
    for match in _URL.finditer(text):
        value = match.group().rstrip(_TRAILING)
        if len(value) > 500:
            continue
        try:
            url = urlsplit(value if "://" in value else f"https://{value}")
            host = url.hostname
            if not host or url.username is not None or url.password is not None:
                continue
            url.port  # Reject an invalid port before passing the URL to the lookup.
        except ValueError:
            continue
        normalized = urlunsplit(url._replace(fragment=""))
        if normalized in links:
            continue
        try:
            ipaddress.ip_address(host)
            is_ip = True
        except ValueError:
            is_ip = False
        links[normalized] = {
            "url": normalized, "status": "unknown",
            "is_shortened": host.rstrip(".").lower() in _SHORTENERS,
            "is_ip": is_ip,
        }
        if len(links) == 10:
            break
    return list(links.values())


def check_links(links):
    key = os.getenv("SAFE_BROWSING_API_KEY", "").strip()
    if not key or not links:
        return links
    try:
        response = requests.post(
            _LOOKUP_URL, params={"key": key},
            json={
                "client": {"clientId": "finsiren", "clientVersion": "1.0"},
                "threatInfo": {
                    "threatTypes": list(_THREAT_TYPES),
                    "platformTypes": ["ANY_PLATFORM"],
                    "threatEntryTypes": ["URL"],
                    "threatEntries": [{"url": item["url"]} for item in links],
                },
            },
            timeout=(1.5, 2.5), allow_redirects=False,
        )
        if response.status_code != 200:
            return links
        payload = response.json()
        if not isinstance(payload, dict) or (payload and "matches" not in payload):
            return links
        matches = {}
        for match in payload.get("matches", []):
            detail = match["threatType"]
            if detail not in _THREAT_TYPES:
                return links
            matches[match["threat"]["url"]] = detail
    except (requests.RequestException, ValueError, TypeError, KeyError):
        return links
    requested = {item["url"] for item in links}
    if not matches.keys() <= requested:
        return links
    return [
        {**item, "status": "threat_found", "threat_type": matches[item["url"]]}
        if item["url"] in matches else {**item, "status": "no_threat_found"}
        for item in links
    ]
