import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import requests
from fastapi.testclient import TestClient

from .main import app
from .references import KOREAN, SYNTHETIC, reference_index


class ChatPipelineTests(TestCase):
    prefix = "/internal/v1/finsiren"
    sample = "긴급 보안 확인을 위해 민감한 정보를 입력하라는 검증용 문자입니다. https://example.invalid/check"

    @staticmethod
    def output(value):
        return {"status": "completed", "output": [{
            "type": "message", "content": [{"type": "output_text", "text": json.dumps(value)}],
        }]}

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        (root / "incidents").mkdir()
        (root / "incidents" / "sample.json").write_text(json.dumps({
            "case_type": "malicious", "message_samples_used": [{"text": self.sample}],
        }), encoding="utf-8")
        csv = root / "messages.csv"
        csv.write_text(
            "content,class\n" + self.sample + ",2\n다른 예시 문자입니다,3\n",
            encoding="utf-8",
        )
        env = patch.dict(os.environ, {
            "AI_SERVICE_TOKEN": "test-token", "GMS_KEY": "test-gateway-key",
            "GMS_BASE_URL": "https://gms.invalid/v1", "GMS_LLM_MODEL": "gpt-test",
            "SMISHING_SYNTHETIC_DIR": str(root), "SMISHING_KOREAN_CSV": str(csv),
        })
        env.start()
        self.addCleanup(env.stop)
        reference_index.cache_clear()
        self.addCleanup(reference_index.cache_clear)
        self.client = TestClient(app, headers={"Authorization": "Bearer test-token"})
        self.addCleanup(self.client.close)

    @patch("ai.llm.requests.post")
    def test_gms_receives_reference_labels_and_produces_structured_analysis(self, post):
        post.return_value.status_code = 200
        post.return_value.json.return_value = self.output({
            "answer": "공식 앱으로 확인하세요.",
            "summary": ["보안 확인 안내입니다.", "정보 입력을 요구합니다.", "공식 앱으로 확인하세요."],
            "requested_action": "정보 입력", "glossary": [{"term": "본인인증", "meaning": "본인 확인"}],
            "risk_score": 75, "risk_factors": ["개인정보 요구"], "action_guide": ["공식 앱 이용"],
        })
        response = self.client.post(self.prefix + "/chat", json={
            "message": self.sample, "history": [], "request_type": "ANALYZE",
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["answer_source"], "gms")
        self.assertEqual(data["analysis"]["risk_level"], "high")
        self.assertEqual(len(data["analysis"]["summary"]), 3)
        self.assertEqual(data["analysis"]["requested_action"], "정보 입력")
        self.assertEqual(data["analysis"]["glossary"][0]["term"], "본인인증")
        self.assertEqual(data["analysis"]["url_results"][0]["status"], "unknown")
        self.assertEqual(post.call_args.args[0], "https://gms.invalid/v1/responses")
        header, _, data = post.call_args.kwargs["json"]["input"].partition("\n")
        self.assertIn("JSON", header)
        request = json.loads(data)
        self.assertNotIn("example.invalid", request["message"])
        cases = request["similar_cases"]
        self.assertEqual({item["source"] for item in cases}, {SYNTHETIC, KOREAN})
        self.assertTrue(all(set(item) == {"source", "label", "similarity"} for item in cases))

    @patch("ai.llm.requests.post", side_effect=requests.Timeout)
    def test_provider_timeout_falls_back_to_local_rules_and_marks_degraded(self, post):
        result = self.client.post(self.prefix + "/chat", json={"message": self.sample, "history": []})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["answer_source"], "rules")
        self.assertIsNotNone(result.json()["analysis"]["risk_score"])
        self.assertEqual(len(result.json()["analysis"]["summary"]), 3)
        ready = self.client.get(self.prefix + "/health")
        self.assertEqual(ready.status_code, 503)
        self.assertTrue(ready.json()["rules_available"])
        self.assertEqual(ready.json()["datasets"], {SYNTHETIC: 1, KOREAN: 1})

    @patch("ai.llm.requests.post")
    def test_voice_question_includes_previous_analysis_and_does_not_create_analysis(self, post):
        post.return_value.status_code = 200
        post.return_value.json.return_value = self.output({
            "answer": "공식 앱을 직접 열어 확인하세요.", "intent": "fraud_response",
        })
        result = self.client.post(self.prefix + "/chat", json={
            "message": "지금 뭘 할까요?", "input_mode": "VOICE", "request_type": "QUESTION",
            "history": [{"role": "user", "content": "이전 문자"}] * 20,
            "previous_analysis": {"summary": ["이전 분석"], "risk_level": "high", "risk_score": 80},
        })
        self.assertEqual(result.status_code, 200)
        self.assertIsNone(result.json()["analysis"])
        header, _, data = post.call_args.kwargs["json"]["input"].partition("\n")
        self.assertIn("JSON", header)
        request = json.loads(data)
        self.assertEqual(len(request["history"]), 20)
        self.assertEqual(request["previous_analysis"]["summary"], ["이전 분석"])
