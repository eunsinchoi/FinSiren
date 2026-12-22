import json
import os
import time

import requests

_last_probe = (None, 0.0, False)


class ModelUnavailable(Exception):
    pass


def configuration():
    base = os.getenv("GMS_BASE_URL", "").strip().rstrip("/")
    key = os.getenv("GMS_KEY", "").strip()
    model = os.getenv("GMS_LLM_MODEL", "").strip()
    if not (base.startswith("https://") and key and model):
        return None
    return base, key, model


def complete(instructions, data, *, timeout=(2, 7)):
    global _last_probe
    config = configuration()
    if not config:
        raise ModelUnavailable
    base, key, model = config
    try:
        response = requests.post(
            f"{base}/responses",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": model,
                "instructions": instructions,
                "input": "Read this JSON data and answer in JSON.\n" + json.dumps(data, ensure_ascii=False),
                "text": {"format": {"type": "json_object"}},
            },
            timeout=timeout,
            allow_redirects=False,
        )
        if response.status_code != 200:
            raise ValueError
        payload = response.json()
        if payload.get("status") not in (None, "completed"):
            raise ValueError
        content = "".join(
            part["text"]
            for item in payload["output"] if item.get("type") == "message"
            for part in item.get("content", []) if part.get("type") == "output_text"
        )
        if len(content) > 24000:
            raise ValueError
        content = content.strip()
        if content.startswith("```") and content.endswith("```"):
            content = content.partition("\n")[2].removesuffix("```").strip()
        value = json.loads(content)
        if not isinstance(value, dict):
            raise ValueError
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as exc:
        _last_probe = (config, time.monotonic(), False)
        raise ModelUnavailable from exc
    _last_probe = (config, time.monotonic(), True)
    return value


def ready():
    config = configuration()
    if not config:
        return False
    cached_config, checked_at, available = _last_probe
    if config == cached_config and time.monotonic() - checked_at < 30:
        return available
    try:
        return complete('Reply only with the JSON object {"ready": true}.', {}, timeout=(2, 10)).get("ready") is True
    except ModelUnavailable:
        return False
