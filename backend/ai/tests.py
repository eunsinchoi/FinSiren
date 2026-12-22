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
from .risk_rules import evaluate
from .url_safety import check_links, extract_links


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
            "SAFE_BROWSING_API_KEY": "",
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
            "risk_level": "DANGER", "risk_score": 75, "scam_type": "scam-1",
            "red_flags": ["개인정보 요구"], "action_guide": ["공식 앱 이용"],
        })
        response = self.client.post(self.prefix + "/chat", json={
            "message": self.sample, "history": [], "request_type": "ANALYZE",
            "scam_type_codes": ["scam-1"],
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["answer_source"], "gms")
        self.assertEqual(data["analysis"]["risk_level"], "high")
        self.assertEqual(data["analysis"]["scam_type"], "scam-1")
        self.assertEqual(len(data["analysis"]["summary"]), 3)
        self.assertEqual(data["analysis"]["requested_action"], "정보 입력")
        self.assertEqual(data["analysis"]["glossary"][0]["term"], "본인인증")
        self.assertEqual(data["analysis"]["url_results"][0]["status"], "unknown")
        self.assertEqual(post.call_args.args[0], "https://gms.invalid/v1/responses")
        header, _, data = post.call_args.kwargs["json"]["input"].partition("\n")
        self.assertIn("JSON", header)
        request = json.loads(data)
        self.assertNotIn("example.invalid", request["message"])
        self.assertEqual(request["url_results"][0]["status"], "unknown")
        self.assertEqual(request["scam_type_codes"], ["scam-1"])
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

    @patch("ai.llm.complete", return_value={
        "answer": "문자에 있는 링크는 누르지 마세요.", "intent": "fraud_response",
    })
    def test_explicit_question_keeps_punctuation_and_skips_analysis(self, complete):
        for message in ("링크를 눌러도 되나요", "링크를 눌러도 되나요?", "링크를 눌러도 되나요.", "이미 눌렀어요"):
            with self.subTest(message=message):
                response = self.client.post(self.prefix + "/chat", json={
                    "message": message, "request_type": "QUESTION", "history": [],
                })
                self.assertEqual(response.status_code, 200, response.content)
                self.assertEqual(response.json()["intent"], "fraud_response")
                self.assertIsNone(response.json()["analysis"])
                self.assertEqual(complete.call_args.args[1]["message"], message)

    @patch("ai.llm.complete", return_value={
        "answer": "공식 앱에서 확인해 주세요.", "intent": "fraud_response",
    })
    def test_voice_defaults_to_a_question_for_different_phrasings(self, complete):
        for message in ("다음에 뭘 해야 해", "저 링크를 이미 눌렀어", "은행에서 온 건지 궁금합니다"):
            with self.subTest(message=message):
                response = self.client.post(self.prefix + "/chat", json={
                    "message": message, "input_mode": "VOICE", "history": [],
                })
                self.assertEqual(response.status_code, 200)
                self.assertIsNone(response.json()["analysis"])
                self.assertEqual(response.json()["intent"], "fraud_response")
                self.assertEqual(complete.call_args.args[1]["message"], message)

    @patch("ai.llm.complete", return_value={
        "answer": "가까운 공식 고객센터에서 확인하세요.", "intent": "fraud_response",
    })
    def test_auto_recognizes_open_ended_typed_questions_without_punctuation(self, complete):
        response = self.client.post(self.prefix + "/chat", json={
            "message": "지금 어디에 신고하면 좋을지", "history": [],
        })
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["analysis"])
        complete.assert_called_once()

    @patch("ai.chatbot.analyze", return_value={"analysis": {"risk_level": "medium"}})
    def test_explicit_analysis_accepts_question_marks_in_received_messages(self, analyze):
        message = "배송 주소가 맞나요?"
        for mode in ("TEXT", "VOICE"):
            with self.subTest(mode=mode):
                response = self.client.post(self.prefix + "/chat", json={
                    "message": message, "input_mode": mode, "request_type": "ANALYZE", "history": [],
                })
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["analysis"]["risk_level"], "medium")
                self.assertEqual(analyze.call_args.args[0], message)
        self.assertEqual(analyze.call_count, 2)

    @patch("ai.chatbot.analyze", return_value={"analysis": {"risk_level": "medium"}})
    def test_auto_keeps_a_pasted_url_with_question_mark_on_analysis_path(self, analyze):
        message = "배송 주소를 확인하세요 https://example.invalid/demo?k=1"
        response = self.client.post(self.prefix + "/chat", json={
            "message": message, "history": [],
            "previous_analysis": {"summary": [], "risk_level": "medium"},
        })
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(analyze.call_args.args[0], message)

    @patch("ai.llm.complete", return_value={
        "answer": "앱도 설치하셨나요?", "intent": "fraud_response",
        "source_ids": ["faq-1", "invented-id", "faq-1"],
    })
    def test_followup_uses_guidance_and_filters_unprovided_sources(self, complete):
        response = self.client.post(self.prefix + "/chat", json={
            "message": "링크를 눌렀어요", "request_type": "QUESTION", "history": [
                {"role": "user", "content": "아직 송금은 안 했어요"},
            ],
            "knowledge": [{
                "id": "faq-1", "title": "링크 클릭 후 대응",
                "url": "/api/v1/finsiren/faq/1/",
                "text": "추가로 앱을 설치하거나 정보를 입력했는지 확인하세요.",
            }],
        })
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["analysis"])
        self.assertEqual(response.json()["sources"], [
            {"title": "링크 클릭 후 대응", "url": "/api/v1/finsiren/faq/1/"},
        ])
        prompt, context = complete.call_args.args
        self.assertIn("가정·질문·부정", prompt)
        self.assertIn("첫 문장", prompt)
        self.assertEqual(context["history"][0]["content"], "아직 송금은 안 했어요")
        self.assertEqual(context["knowledge"][0]["id"], "faq-1")

    @patch.dict(os.environ, {"SAFE_BROWSING_API_KEY": "google-test-key"})
    @patch("ai.url_safety.requests.post")
    @patch("ai.llm.complete")
    def test_confirmed_url_threat_cannot_be_downgraded_by_gms(self, complete, lookup):
        url = "https://example.invalid/check"
        lookup.return_value.status_code = 200
        lookup.return_value.json.return_value = {
            "matches": [{"threatType": "SOCIAL_ENGINEERING", "threat": {"url": url}}],
        }
        complete.return_value = {
            "answer": "확인이 필요합니다.", "summary": ["안내", "내용", "확인"],
            "requested_action": "확인", "glossary": [], "red_flags": [],
            "action_guide": ["공식 확인"], "risk_level": "SAFE", "risk_score": 0,
            "scam_type": "invented-type",
        }
        response = self.client.post(self.prefix + "/chat", json={
            "message": self.sample, "history": [], "scam_type_codes": ["scam-1"],
        })
        self.assertEqual(response.status_code, 200)
        result = response.json()["analysis"]
        self.assertEqual((result["risk_level"], result["risk_score"]), ("high", 100))
        self.assertEqual(result["url_results"][0]["status"], "threat_found")
        self.assertIsNone(result["scam_type"])
        self.assertIn("threat_found", str(complete.call_args.args[1]["url_results"]))
        self.assertNotIn(url, str(complete.call_args.args[1]))
        self.assertEqual(lookup.call_args.args[0], "https://safebrowsing.googleapis.com/v4/threatMatches:find")
        self.assertEqual(lookup.call_args.kwargs["json"]["threatInfo"]["threatEntries"], [{"url": url}])

    @patch("ai.llm.complete")
    def test_word_signals_alone_cannot_be_reported_as_high(self, complete):
        complete.return_value = {
            "answer": "내용을 공식 경로에서 확인해 주세요.", "summary": ["문자", "안내", "확인"],
            "requested_action": "확인", "glossary": [], "red_flags": [],
            "action_guide": ["공식 확인"], "risk_level": "DANGER", "risk_score": 95,
            "scam_type": None,
        }
        response = self.client.post(self.prefix + "/chat", json={
            "message": "은행에서 계정 정지와 본인인증 관련 안내를 보냈습니다.", "history": [],
        })
        self.assertEqual(response.json()["analysis"]["risk_level"], "medium")


class RiskRuleTests(TestCase):
    @patch.dict(os.environ, {"SAFE_BROWSING_API_KEY": ""})
    def test_rule_scores_distinguish_caution_unknown_and_normal(self):
        self.assertIsNone(evaluate("오늘 친구와 같이 점심 먹고 산책했어요.").score)
        self.assertIsNone(evaluate("입금").score)
        self.assertEqual(evaluate("은행 계정 정지 및 본인인증 관련 안내입니다.").score, 30)
        plain = evaluate("은행 긴급 결제 확인을 안내합니다.")
        official = evaluate("은행 긴급 결제 확인을 안내합니다. 공식 앱에서 확인하세요.")
        self.assertLess(official.score, plain.score)
        self.assertLess(official.score, 30)
        self.assertGreaterEqual(
            evaluate("은행 긴급 정지 안내: 링크에서 개인정보를 입력하세요. https://example.invalid/check").score,
            70,
        )
        self.assertGreaterEqual(evaluate("안내 사항은 [마스킹]으로 전화하세요.").score, 30)
        self.assertTrue(extract_links("확인은 bit.ly/example 에서")[0]["is_shortened"])
        self.assertTrue(extract_links("확인은 http://192.0.2.1/demo 에서")[0]["is_ip"])

    @patch.dict(os.environ, {"SAFE_BROWSING_API_KEY": "google-test-key"})
    @patch("ai.url_safety.requests.post")
    def test_no_match_and_lookup_failure_are_distinct(self, post):
        links = extract_links("확인 링크 https://example.invalid")
        post.return_value.status_code = 200
        post.return_value.json.return_value = {}
        self.assertEqual(check_links(links)[0]["status"], "no_threat_found")
        post.side_effect = requests.Timeout
        self.assertEqual(check_links(links)[0]["status"], "unknown")
