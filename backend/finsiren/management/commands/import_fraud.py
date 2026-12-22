import json
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ai.url_safety import redact_urls
from finsiren.masking import mask_personal_information
from finsiren.models import Fraud, ScamSample

_FIELDS = {
    "category", "title", "summary", "description", "prevention",
    "response_guide", "source", "source_url",
}
_SAMPLE_SOURCE = "fraud.json"
_SAMPLE_HEADING = "[예시 문자]"


def read_entries(path):
    try:
        rows = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise CommandError(f"사기 유형 JSON을 읽을 수 없습니다: {path}") from exc
    if not isinstance(rows, list) or not rows:
        raise CommandError("사기 유형 JSON은 비어 있지 않은 fixture 배열이어야 합니다.")

    seen_codes = set()
    entries = []
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict) or row.get("model") != "finsiren.fraud":
            raise CommandError(f"{index}번 항목의 모델은 finsiren.fraud여야 합니다.")
        fields = row.get("fields")
        pk = row.get("pk")
        if not isinstance(fields, dict) or not _FIELDS <= fields.keys():
            raise CommandError(f"{index}번 항목에 필수 사기 유형 필드가 없습니다.")
        code = fields.get("code")
        if code is None and type(pk) is int and pk > 0:
            code = f"scam-{pk}"
        if not isinstance(code, str) or not code.strip():
            raise CommandError(f"{index}번 항목에 사기 유형 코드나 양의 정수 PK가 필요합니다.")
        code = code.strip()
        if code in seen_codes:
            raise CommandError(f"사기 유형 코드가 중복됩니다: {code}")
        seen_codes.add(code)

        values = {name: fields[name] for name in _FIELDS}
        if not all(isinstance(value, str) for value in values.values()):
            raise CommandError(f"{index}번 항목의 필드는 문자열이어야 합니다.")

        description, separator, sample = values["description"].partition(_SAMPLE_HEADING)
        safe_sample = mask_personal_information(redact_urls(sample.strip())) if separator else ""
        if safe_sample:
            values["description"] = f"{description.rstrip()}\n\n{_SAMPLE_HEADING}\n{safe_sample}"
        entries.append((code, values, description.strip(), safe_sample))
    return entries


class Command(BaseCommand):
    help = "fraud.json에서 사기 유형을 추가하거나 기존 코드의 콘텐츠를 갱신합니다."

    def add_arguments(self, parser):
        parser.add_argument("path", nargs="?", type=Path, default=settings.BASE_DIR.parent / "fraud.json")
        parser.add_argument("--dry-run", action="store_true", help="변경을 검사하고 저장하지 않습니다.")

    @transaction.atomic
    def handle(self, *args, **options):
        entries = read_entries(options["path"])
        created = updated = unchanged = sample_changes = 0
        for code, values, method, sample_text in entries:
            fraud = Fraud.objects.select_for_update().filter(code=code).first()
            is_new = fraud is None
            if is_new:
                fraud = Fraud(code=code)
            if not fraud.method and method:
                values["method"] = method
            changes = {name: value for name, value in values.items() if getattr(fraud, name) != value}
            for name, value in changes.items():
                setattr(fraud, name, value)
            try:
                fraud.full_clean()
            except ValidationError as exc:
                raise CommandError(f"{code} 필드 검증 실패: {exc.message_dict}") from exc
            if is_new:
                fraud.save()
                created += 1
            elif changes:
                fraud.save(update_fields=tuple(changes))
                updated += 1
            else:
                unchanged += 1

            if sample_text:
                sample = fraud.samples.filter(source=_SAMPLE_SOURCE).order_by("pk").first()
                if sample is None:
                    ScamSample.objects.create(scam_type=fraud, source=_SAMPLE_SOURCE, sample_text=sample_text)
                    sample_changes += 1
                elif sample.sample_text != sample_text:
                    sample.sample_text = sample_text
                    sample.save(update_fields=["sample_text"])
                    sample_changes += 1

        if options["dry_run"]:
            transaction.set_rollback(True)
        prefix = "검증만 완료" if options["dry_run"] else "반영 완료"
        self.stdout.write(self.style.SUCCESS(
            f"{prefix} · 신규 {created} · 갱신 {updated} · 동일 {unchanged} · 예시 변경 {sample_changes}",
        ))
