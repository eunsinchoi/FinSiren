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


_REPRESENTATIVE_NUMBER = re.compile(r"(?<![0-9])(?:15|16|18)\d{2}[ .-]?\d{4}(?![0-9])")


def mentions_representative_number(text):
    """Preserve a public-number format signal without sending the number itself."""
    return bool(_REPRESENTATIVE_NUMBER.search(text))
