import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from rest_framework.test import APITestCase

from .models import Fraud, ScamSample


class FraudImportTests(APITestCase):
    fixtures = ["demo"]
    endpoint = "/api/v1/finsiren/fraud/"

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.fixture = Path(folder.name) / "fraud.json"

    def row(self, pk, title="금융기관 사칭"):
        return {
            "model": "finsiren.fraud", "pk": pk,
            "fields": {
                "title": title, "category": "agency", "summary": "사칭 주의",
                "description": "기관을 가장하는 수법입니다.\n[예시 문자]\n확인 주소 https://example.invalid/123",
                "prevention": "공식 앱으로 확인하세요.", "response_guide": "공식 신고처를 이용하세요.",
                "source": "예시 출처", "source_url": "https://example.com/",
            },
        }

    def save_fixture(self, *rows):
        self.fixture.write_text(json.dumps(rows, ensure_ascii=False))

    def test_reimport_keeps_ids_and_admin_edits(self):
        existing = Fraud.objects.get(code="scam-1")
        existing.method = "관리자가 작성한 수법"
        existing.save(update_fields=["method"])
        self.save_fixture(self.row(1), self.row(2, "정부기관 사칭"))

        call_command("import_fraud", self.fixture, dry_run=True)
        self.assertEqual(Fraud.objects.count(), 1)
        self.assertFalse(ScamSample.objects.exists())

        call_command("import_fraud", self.fixture)
        call_command("import_fraud", self.fixture)
        existing.refresh_from_db()
        self.assertEqual(existing.title, "금융기관 사칭")
        self.assertEqual(existing.method, "관리자가 작성한 수법")
        self.assertEqual(existing.samples.count(), 1)
        self.assertNotIn("example.invalid", existing.samples.get().sample_text)

        detail = self.client.get(f"{self.endpoint}{existing.pk}/").json()
        self.assertEqual(detail["code"], "scam-1")
        self.assertEqual(detail["method"], "관리자가 작성한 수법")
        self.assertEqual(detail["samples"][0]["sample_text"], "확인 주소 [링크]")
        self.assertIn("공식 신고처", detail["response_guide"])

    def test_invalid_entry_rolls_back_entire_file(self):
        self.save_fixture(self.row(2), self.row(3, "가" * 51))
        with self.assertRaises(CommandError):
            call_command("import_fraud", self.fixture)
        self.assertFalse(Fraud.objects.filter(code="scam-2").exists())
        self.assertFalse(ScamSample.objects.exists())

    def test_pagination_and_admin_editor(self):
        self.save_fixture(*(self.row(i, f"예시 사기 유형 {i}") for i in range(1, 12)))
        call_command("import_fraud", self.fixture)
        first = self.client.get(self.endpoint, {"category": "agency"}).json()
        second = self.client.get(self.endpoint, {"category": "agency", "page": 2}).json()
        self.assertEqual(first["count"], 11)
        self.assertEqual(len(first["results"]), 10)
        self.assertTrue(first["next"])
        self.assertEqual(second["results"][0]["code"], "scam-11")

        staff = get_user_model().objects.create_superuser(username="staff")
        self.client.force_login(staff)
        item = Fraud.objects.get(code="scam-1")
        response = self.client.get(f"/admin/finsiren/fraud/{item.pk}/change/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "samples-0-sample_text")
