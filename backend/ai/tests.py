import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import requests

from finsiren.errors import ServiceError

from .service import chat_response, health_status
from .references import SMISHING_SOURCE, reference_index
from .risk_rules import evaluate
from .url_safety import check_links, extract_links


class ChatPipelineTests(TestCase):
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
        self.fixture_path = root / SMISHING_SOURCE
        self.fixture_path.write_text(json.dumps([
            {"model": "finsiren.smishingsample", "pk": 1,
             "fields": {"content": self.sample, "is_smishing": True}},
            {"model": "finsiren.smishingsample", "pk": 2,
             "fields": {"content": "다른 예시 문자입니다", "is_smishing": False}},
        ]), encoding="utf-8")
        fixture_patch = patch("ai.references.SMISHING_SAMPLES_PATH", self.fixture_path)
        fixture_patch.start()
        self.addCleanup(fixture_patch.stop)
        env = patch.dict(os.environ, {
            "GMS_KEY": "test-gateway-key",
            "GMS_BASE_URL": "https://gms.invalid/v1", "GMS_LLM_MODEL": "gpt-test",
            "SAFE_BROWSING_API_KEY": "",
        })
        env.start()
        self.addCleanup(env.stop)
        reference_index.cache_clear()
        self.addCleanup(reference_index.cache_clear)

    @patch("ai.chatbot.respond")
    def test_direct_chat_validates_input_before_calling_model(self, respond):
        with self.assertRaises(ServiceError) as error:
            chat_response({"message": "질문", "history": [], "request_type": "INVALID"})
        self.assertEqual(error.exception.status_code, 400)
        respond.assert_not_called()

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
        response = chat_response({
            "message": self.sample, "history": [], "request_type": "ANALYZE",
            "scam_type_codes": ["scam-1"],
        })
        data = response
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
        self.assertEqual({item["source"] for item in cases}, {SMISHING_SOURCE})
        self.assertEqual(response["sources"], [{"title": SMISHING_SOURCE, "url": None}])
        self.assertTrue(all(set(item) == {"source", "label", "similarity"} for item in cases))

    @patch("ai.llm.requests.post", side_effect=requests.Timeout)
    def test_provider_timeout_falls_back_to_local_rules_and_marks_degraded(self, post):
        result = chat_response({"message": self.sample, "history": []})
        self.assertEqual(result["answer_source"], "rules")
        self.assertIsNotNone(result["analysis"]["risk_score"])
        self.assertEqual(len(result["analysis"]["summary"]), 3)
        ready = health_status()
        self.assertEqual(ready["status"], "degraded")
        self.assertTrue(ready["rules_available"])
        self.assertEqual(ready["datasets"], {SMISHING_SOURCE: 2})

    @patch("ai.llm.requests.post", side_effect=requests.Timeout)
    def test_fixture_smishing_label_counts_toward_smishing_score(self, post):
        message = "긴급 안내입니다. 개인정보를 입력하세요."
        self.fixture_path.write_text(json.dumps([{
            "model": "finsiren.smishingsample", "pk": 1,
            "fields": {"content": message, "is_smishing": True},
        }]), encoding="utf-8")
        baseline = evaluate(message).score

        result = chat_response({"message": message, "history": [], "request_type": "ANALYZE"})

        self.assertEqual(result["analysis"]["risk_score"], baseline + 22)
        self.assertEqual(result["analysis"]["prediction"], "suspected_smishing")

    @patch("ai.llm.requests.post")
    def test_voice_question_includes_previous_analysis_and_does_not_create_analysis(self, post):
        post.return_value.status_code = 200
        post.return_value.json.return_value = self.output({
            "answer": "공식 앱을 직접 열어 확인하세요.", "intent": "fraud_response",
        })
        result = chat_response({
            "message": "지금 뭘 할까요?", "input_mode": "VOICE", "request_type": "QUESTION",
            "history": [{"role": "user", "content": "이전 문자"}] * 20,
            "previous_analysis": {"summary": ["이전 분석"], "risk_level": "high", "risk_score": 80},
        })
        self.assertIsNone(result["analysis"])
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
                response = chat_response({
                    "message": message, "request_type": "QUESTION", "history": [],
                })
                self.assertEqual(response["intent"], "fraud_response")
                self.assertIsNone(response["analysis"])
                self.assertEqual(complete.call_args.args[1]["message"], message)

    @patch("ai.llm.complete", return_value={
        "answer": "공식 앱에서 확인해 주세요.", "intent": "fraud_response",
    })
    def test_voice_defaults_to_a_question_for_different_phrasings(self, complete):
        for message in ("다음에 뭘 해야 해", "저 링크를 이미 눌렀어", "은행에서 온 건지 궁금합니다"):
            with self.subTest(message=message):
                response = chat_response({
                    "message": message, "input_mode": "VOICE", "history": [],
                })
                self.assertIsNone(response["analysis"])
                self.assertEqual(response["intent"], "fraud_response")
                self.assertEqual(complete.call_args.args[1]["message"], message)

    @patch("ai.llm.complete", return_value={
        "answer": "가까운 공식 고객센터에서 확인하세요.", "intent": "fraud_response",
    })
    def test_auto_recognizes_open_ended_typed_questions_without_punctuation(self, complete):
        response = chat_response({
            "message": "지금 어디에 신고하면 좋을지", "history": [],
        })
        self.assertIsNone(response["analysis"])
        complete.assert_called_once()

    @patch("ai.chatbot.analyze", return_value={"analysis": {"risk_level": "medium"}})
    def test_explicit_analysis_accepts_question_marks_in_received_messages(self, analyze):
        message = "배송 주소가 맞나요?"
        for mode in ("TEXT", "VOICE"):
            with self.subTest(mode=mode):
                response = chat_response({
                    "message": message, "input_mode": mode, "request_type": "ANALYZE", "history": [],
                })
                self.assertEqual(response["analysis"]["risk_level"], "medium")
                self.assertEqual(analyze.call_args.args[0], message)
        self.assertEqual(analyze.call_count, 2)

    @patch("ai.chatbot.analyze", return_value={"analysis": {"risk_level": "medium"}})
    def test_auto_keeps_a_pasted_url_with_question_mark_on_analysis_path(self, analyze):
        message = "배송 주소를 확인하세요 https://example.invalid/demo?k=1"
        response = chat_response({
            "message": message, "history": [],
            "previous_analysis": {"summary": [], "risk_level": "medium"},
        })
        self.assertEqual(analyze.call_args.args[0], message)

    @patch("ai.llm.complete", return_value={
        "answer": "앱도 설치하셨나요?", "intent": "fraud_response",
        "source_ids": ["faq-1", "invented-id", "faq-1"],
    })
    def test_followup_uses_guidance_and_filters_unprovided_sources(self, complete):
        response = chat_response({
            "message": "링크를 눌렀어요", "request_type": "QUESTION", "history": [
                {"role": "user", "content": "아직 송금은 안 했어요"},
            ],
            "knowledge": [{
                "id": "faq-1", "title": "링크 클릭 후 대응",
                "url": "/api/v1/finsiren/faq/1/",
                "text": "추가로 앱을 설치하거나 정보를 입력했는지 확인하세요.",
            }],
        })
        self.assertIsNone(response["analysis"])
        self.assertEqual(response["sources"], [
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
        response = chat_response({
            "message": self.sample, "history": [], "scam_type_codes": ["scam-1"],
        })
        result = response["analysis"]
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
        response = chat_response({
            "message": "은행에서 계정 정지와 본인인증 관련 안내를 보냈습니다.", "history": [],
        })
        self.assertEqual(response["analysis"]["risk_level"], "medium")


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


class ReferenceFixtureTests(TestCase):
    def setUp(self):
        reference_index.cache_clear()
        self.addCleanup(reference_index.cache_clear)

    def test_fixture_boolean_labels_are_searched_and_duplicates_are_removed(self):
        smishing = "은행 긴급 안내입니다. 개인정보를 입력하세요."
        benign = "주문하신 택배가 오늘 배송 예정입니다."
        with TemporaryDirectory() as folder:
            fixture = Path(folder) / SMISHING_SOURCE
            fixture.write_text(json.dumps([
                {"model": "finsiren.smishingsample", "fields": {"content": smishing, "is_smishing": True}},
                {"model": "finsiren.smishingsample", "fields": {"content": benign, "is_smishing": False}},
                {"model": "finsiren.smishingsample", "fields": {"content": smishing, "is_smishing": True}},
            ]), encoding="utf-8")
            with patch("ai.references.SMISHING_SAMPLES_PATH", fixture):
                index = reference_index()
                self.assertEqual(index.counts, {SMISHING_SOURCE: 2})
                self.assertEqual(index.match(smishing)[0]["label"], "malicious")
                self.assertEqual(index.match(benign)[0]["label"], "benign")
                self.assertEqual(index.match(smishing)[0]["source"], SMISHING_SOURCE)

    @patch("ai.llm.ready", return_value=True)
    def test_missing_or_invalid_fixture_marks_readiness_degraded(self, ready):
        with TemporaryDirectory() as folder:
            fixture = Path(folder) / SMISHING_SOURCE
            for value in (None, "{invalid", json.dumps([
                {"model": "finsiren.smishingsample",
                 "fields": {"content": "정상 문자인지 확인하세요.", "is_smishing": "false"}},
            ])):
                with self.subTest(value=value):
                    if value is not None:
                        fixture.write_text(value, encoding="utf-8")
                    reference_index.cache_clear()
                    with patch("ai.references.SMISHING_SAMPLES_PATH", fixture), self.assertLogs("ai.references"):
                        result = health_status()
                    self.assertEqual(result["status"], "degraded")
                    self.assertTrue(result["model_loaded"])
                    self.assertEqual(result["datasets"], {SMISHING_SOURCE: 0})

    def test_bundled_fixture_works_in_deployment_without_data_directory(self):
        from .references import SMISHING_SAMPLES_PATH

        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "ai").mkdir()
            (root / "ai" / "__init__.py").write_text("")
            shutil.copy2(Path(__file__).with_name("references.py"), root / "ai" / "references.py")
            fixtures = root / "finsiren" / "fixtures"
            fixtures.mkdir(parents=True)
            shutil.copy2(SMISHING_SAMPLES_PATH, fixtures / SMISHING_SOURCE)
            self.assertFalse((root / "data").exists())
            program = """
import json
from ai.references import SMISHING_SOURCE, SMISHING_SAMPLES_PATH, reference_index
rows = json.loads(SMISHING_SAMPLES_PATH.read_text())
index = reference_index()
assert 0 < index.counts[SMISHING_SOURCE] <= len(rows)
for expected in (True, False):
    row = next(row for row in rows if row["fields"]["is_smishing"] is expected)
    matches = index.match(row["fields"]["content"])
    label = "malicious" if expected else "benign"
    assert any(match["label"] == label and match["source"] == SMISHING_SOURCE for match in matches)
"""
            result = subprocess.run(
                [sys.executable, "-c", program], cwd=root,
                env={**os.environ, "PYTHONPATH": str(root), "PYTHONDONTWRITEBYTECODE": "1"},
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
