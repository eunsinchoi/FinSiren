import re

_SENSITIVE_TEXT = re.compile(
    r"(?P<url>(?:https?://|www\.)[^\s<>\"']+)"
    r"|[\w.%+-]+@[\w-]+(?:\.[\w-]+)+"
    r"|\+?\(?\d(?:[ .()-]{0,3}\d){5,}\)?",
    flags=re.IGNORECASE,
)


def mask_personal_information(text):
    """Mask email addresses and long numeric identifiers while retaining URLs."""
    return _SENSITIVE_TEXT.sub(lambda match: match.group("url") or "[마스킹]", text)
