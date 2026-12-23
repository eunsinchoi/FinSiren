import json
import logging
import math
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

SMISHING_SOURCE = "smishing_samples.json"
SMISHING_SAMPLES_PATH = Path(__file__).resolve().parents[1] / "finsiren" / "fixtures" / SMISHING_SOURCE
logger = logging.getLogger(__name__)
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


def _records():
    rows = json.loads(SMISHING_SAMPLES_PATH.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list):
        raise ValueError("스미싱 fixture는 배열이어야 합니다.")
    for row in rows:
        if not isinstance(row, dict) or row.get("model") != "finsiren.smishingsample":
            raise ValueError("스미싱 fixture 모델을 확인해 주세요.")
        fields = row.get("fields")
        if not isinstance(fields, dict):
            raise ValueError("스미싱 fixture 필드를 확인해 주세요.")
        content = fields.get("content")
        is_smishing = fields.get("is_smishing")
        if not isinstance(content, str) or not content.strip() or type(is_smishing) is not bool:
            raise ValueError("문자 원문과 Boolean 스미싱 라벨이 필요합니다.")
        yield SMISHING_SOURCE, "malicious" if is_smishing else "benign", content


@lru_cache(maxsize=1)
def reference_index():
    try:
        return ReferenceIndex(_records())
    except (OSError, UnicodeError, ValueError):
        logger.warning("스미싱 참고 fixture를 읽을 수 없습니다. %s", SMISHING_SAMPLES_PATH)
        return ReferenceIndex(())
