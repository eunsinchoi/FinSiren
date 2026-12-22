import csv
import json
import math
import os
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SYNTHETIC = "KR-MOB-SMISHING-100-v1"
KOREAN = "meal-bbang/Korean_message"
KOREAN_URL = "https://huggingface.co/datasets/meal-bbang/Korean_message"
_LABELS = {"1": "benign", "2": "malicious"}
_SYNTHETIC_LABELS = {"benign", "benign_lookalike", "malicious"}
_URL = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)


def without_urls(text):
    return _URL.sub("[링크]", text)


def features(text):
    # Ignore literal links and numbers so matches reflect wording rather than identifiers.
    normalized = re.sub(r"[^가-힣a-z]", "", _URL.sub("", text.lower()))
    return {normalized[i:i + 3] for i in range(len(normalized) - 2)}


class ReferenceIndex:
    def __init__(self, records):
        self.postings = defaultdict(list)
        self.labels = []
        self.sizes = []
        self.counts = Counter()
        seen = set()
        for source, label, text in records:
            tokens = features(text)
            if not tokens:
                continue
            key = source, label, frozenset(tokens)
            if key in seen:
                continue
            seen.add(key)
            index = len(self.labels)
            self.labels.append((source, label))
            self.sizes.append(len(tokens))
            self.counts[source] += 1
            for token in tokens:
                self.postings[token].append(index)

    def match(self, text):
        query = features(text)
        if len(query) < 5:
            return []
        overlaps = Counter(index for token in query for index in self.postings.get(token, ()))
        best = {}
        for index, overlap in overlaps.items():
            source, label = self.labels[index]
            score = overlap / math.sqrt(self.sizes[index] * len(query))
            key = source, label
            if overlap >= 5 and score >= 0.34 and score > best.get(key, 0):
                best[key] = score
        return [
            {"source": source, "label": label, "similarity": round(score, 3)}
            for (source, label), score in sorted(best.items(), key=lambda item: (-item[1], item[0]))
        ]


def _records(synthetic, korean):
    for path in sorted(synthetic.glob("incidents/*.json")):
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
            label = row["case_type"]
            if label in _SYNTHETIC_LABELS:
                for sample in row["message_samples_used"]:
                    if isinstance(sample.get("text"), str):
                        yield SYNTHETIC, label, sample["text"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
    try:
        with korean.open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                label = _LABELS.get((row.get("class") or "").strip())
                if label and row.get("content"):
                    yield KOREAN, label, row["content"]
    except (OSError, UnicodeError, csv.Error):
        return


@lru_cache(maxsize=1)
def reference_index():
    candidates = sorted(DATA_DIR.glob(f"*/{SYNTHETIC}"))
    default_synthetic = candidates[0] if candidates else DATA_DIR / SYNTHETIC
    synthetic = Path(os.getenv("SMISHING_SYNTHETIC_DIR") or default_synthetic)
    korean = Path(os.getenv("SMISHING_KOREAN_CSV") or DATA_DIR / "lgaidataset.csv")
    return ReferenceIndex(_records(synthetic, korean))
