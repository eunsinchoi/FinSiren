import json
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from finsiren.models import FAQ

_FIELDS = {"category", "question", "answer", "order"}


def read_entries(path):
    try:
        rows = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise CommandError(f"FAQ JSON을 읽을 수 없습니다: {path}") from exc
    if not isinstance(rows, list) or not rows:
        raise CommandError("FAQ JSON은 비어 있지 않은 fixture 배열이어야 합니다.")

    seen = set()
    entries = []
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict) or row.get("model") != "finsiren.faq":
            raise CommandError(f"{index}번 항목의 모델은 finsiren.faq여야 합니다.")
        fields = row.get("fields")
        if not isinstance(fields, dict) or not _FIELDS - {"order"} <= fields.keys() <= _FIELDS:
            raise CommandError(f"{index}번 항목의 FAQ 필드를 확인해 주세요.")
        if not all(isinstance(fields[name], str) for name in ("category", "question", "answer")):
            raise CommandError(f"{index}번 항목의 카테고리·질문·답변은 문자열이어야 합니다.")
        order = fields.get("order")
        if order is not None and type(order) is not int:
            raise CommandError(f"{index}번 항목의 순서는 정수 또는 null이어야 합니다.")

        item = FAQ(
            category=fields["category"].strip(), question=fields["question"].strip(),
            answer=fields["answer"].strip(), order=order,
        )
        identity = (item.category, item.question)
        if identity in seen:
            raise CommandError(f"{index}번 항목의 카테고리와 질문이 중복됩니다.")
        seen.add(identity)
        try:
            item.full_clean()
        except ValidationError as exc:
            raise CommandError(f"{index}번 항목의 FAQ 데이터가 잘못됐습니다: {exc.message_dict}") from exc
        entries.append(item)
    return entries


class Command(BaseCommand):
    help = "faq.json의 질문을 추가하거나 같은 카테고리와 질문의 답변을 갱신합니다."

    def add_arguments(self, parser):
        parser.add_argument("path", nargs="?", type=Path, default=settings.BASE_DIR.parent / "faq.json")
        parser.add_argument("--dry-run", action="store_true", help="변경을 검사하고 저장하지 않습니다.")

    @transaction.atomic
    def handle(self, *args, **options):
        created = updated = unchanged = 0
        for item in read_entries(options["path"]):
            try:
                existing = FAQ.objects.select_for_update().get(
                    category=item.category, question=item.question,
                )
            except FAQ.DoesNotExist:
                item.save()
                created += 1
                continue
            except FAQ.MultipleObjectsReturned as exc:
                raise CommandError("DB에 같은 카테고리와 질문이 여러 개 있습니다.") from exc

            if (existing.answer, existing.order) == (item.answer, item.order):
                unchanged += 1
                continue
            existing.answer = item.answer
            existing.order = item.order
            existing.save(update_fields=["answer", "order"])
            updated += 1

        if options["dry_run"]:
            transaction.set_rollback(True)
        prefix = "검증만 완료" if options["dry_run"] else "반영 완료"
        self.stdout.write(self.style.SUCCESS(
            f"{prefix} · 신규 {created} · 갱신 {updated} · 동일 {unchanged}",
        ))
