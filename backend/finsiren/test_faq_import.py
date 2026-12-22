import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command
from rest_framework.test import APITestCase

from .models import FAQ


class FAQImportTests(APITestCase):
    fixtures = ["demo"]
    endpoint = "/api/v1/finsiren/faq/"

    def test_preserves_existing_id_and_serves_imported_categories_in_order(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "faq.json"
            path.write_text(json.dumps([
                {"model": "finsiren.faq", "pk": 1, "fields": {
                    "category": "usage", "question": "가입이 필요한가요?", "answer": "일부 기능에 필요합니다.", "order": 1,
                }},
                {"model": "finsiren.faq", "pk": 11, "fields": {
                    "category": "smishing", "question": "스미싱이 무엇인가요?", "answer": "문자 사기입니다.", "order": 2,
                }},
            ]), encoding="utf-8")
            call_command("import_faq", path, dry_run=True)
            self.assertEqual(FAQ.objects.count(), 1)
            call_command("import_faq", path)
            call_command("import_faq", path)

        self.assertEqual(FAQ.objects.count(), 2)
        result = self.client.get(self.endpoint)
        self.assertEqual(result.status_code, 200)
        self.assertEqual([item["category"] for item in result.json()], ["usage", "smishing"])
        self.assertEqual(self.client.get(self.endpoint + "1/").json()["answer"], "문자 사기입니다.")
        filtered = self.client.get(self.endpoint, {"category": "usage", "keyword": "가입"}).json()
        self.assertEqual([item["question"] for item in filtered], ["가입이 필요한가요?"])
