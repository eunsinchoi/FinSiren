import re
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import resolve
from rest_framework.test import APITestCase

from finsiren.models import Analysis, Fraud, Message
from accounts.verification import issue_password_verification

BASE = "/api/v1/finsiren/"
User = get_user_model()


class ContractTests(APITestCase):
    fixtures = ["demo"]

    def test_routes_from_spec(self):
        spec = Path(settings.BASE_DIR).parent / "docs" / "FinSiren_API_명세서.md"
        rows = re.findall(r"\| ((?:AI|API)-\d+) \| [^|]+ \| (GET|POST|PUT|DELETE|PATCH) \| `([^`]+)`", spec.read_text())
        self.assertGreaterEqual(len(rows), 21)
        for code, method, url in rows:
            with self.subTest(code=code):
                view = resolve(re.sub(r"\{[^}]+\}", "1", url)).func.cls
                self.assertIn(method, view().allowed_methods)

    def test_accounts(self):
        url = BASE + "accounts/"
        credentials = {"username": "tester", "password": "RiverMango1234!"}
        signup = self.client.post(url + "signup/", {
            **credentials, "password_confirm": credentials["password"], "nickname": "핀사이렌",
            "age_group": "60대 이상",
        }, format="json")
        self.assertEqual(signup.status_code, 201, signup.content)
        profile = {
            "id": signup.json()["id"], "username": "tester", "nickname": "핀사이렌",
            "age_group": "60대 이상", "easy_mode": True,
        }
        self.assertEqual(signup.json(), profile)
        user = User.objects.get(pk=profile["id"])
        self.assertEqual(user.email, "")
        self.assertTrue(user.easy_mode)
        tokens = self.client.post(url + "login/", credentials, format="json").json()
        self.assertEqual(tokens["user"], profile)
        data = {"refresh": tokens["refresh"]}
        self.assertEqual(self.client.post(url + "token/refresh/", data, format="json").status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + tokens["access"])
        self.assertEqual(self.client.post(url + "logout/", data, format="json").status_code, 200)
        self.assertEqual(self.client.post(url + "token/refresh/", data, format="json").status_code, 401)

    def test_signup_profile_validation(self):
        url = BASE + "accounts/signup/"
        payload = {
            "username": "tester", "password": "RiverMango1234!",
            "password_confirm": "RiverMango1234!",
        }
        self.assertEqual(self.client.post(url, payload, format="json").status_code, 400)
        payload["nickname"] = "핀사이렌"
        invalid = self.client.post(url, {**payload, "age_group": "미정"}, format="json")
        self.assertEqual(invalid.status_code, 400)
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.json()["age_group"])
        self.assertIs(response.json()["easy_mode"], False)

    def test_login_with_existing_account_without_profile(self):
        user = User.objects.create_user("existing", password="RiverMango1234!")
        response = self.client.post(BASE + "accounts/login/", {
            "username": user.username, "password": "RiverMango1234!",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["user"], {
            "id": user.pk, "username": "existing", "nickname": None,
            "age_group": None, "easy_mode": False,
        })

    def test_me_reads_and_updates_only_own_profile(self):
        url = BASE + "accounts/me/"
        user = User.objects.create_user("tester", nickname="처음", age_group="60대", easy_mode=True)
        other = User.objects.create_user("other", nickname="다른 회원")
        self.assertEqual(self.client.get(url).status_code, 401)
        self.assertEqual(self.client.patch(url, {"easy_mode": False}, format="json").status_code, 401)

        self.client.force_authenticate(user)
        self.assertEqual(self.client.get(url).json(), {
            "id": user.pk, "username": "tester", "nickname": "처음",
            "age_group": "60대", "easy_mode": True,
        })
        toggled = self.client.patch(url, {"easy_mode": False}, format="json")
        self.assertEqual(toggled.status_code, 200)
        self.assertEqual(toggled.json()["nickname"], "처음")
        self.assertFalse(toggled.json()["easy_mode"])

        self.client.credentials(HTTP_X_PASSWORD_VERIFICATION=issue_password_verification(user))
        changed = self.client.patch(url, {
            "nickname": "새 이름", "age_group": None, "id": other.pk,
            "username": "changed", "is_staff": True,
        }, format="json")
        self.assertEqual(changed.status_code, 200)
        self.assertIsNone(changed.json()["age_group"])
        user.refresh_from_db()
        other.refresh_from_db()
        self.assertEqual((user.username, user.nickname), ("changed", "새 이름"))
        self.assertFalse(user.is_staff)
        self.assertEqual(other.nickname, "다른 회원")
        invalid = self.client.patch(url, {"age_group": "미정"}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(self.client.put(url, {}, format="json").status_code, 405)

    def test_information(self):
        for name in ("faq", "fraud", "finance"):
            url = BASE + name + "/"
            detail = self.client.get(url + "1/").json()
            result = self.client.get(url, {"category": detail["category"], "keyword": detail.get("title") or detail["question"]}).json()
            items = result if name == "faq" else result["results"]
            self.assertEqual(items[0]["id"], 1)

    def test_chat(self):
        url = BASE + "chat/sessions/"
        self.assertEqual(self.client.get(url).status_code, 401)
        owner = User.objects.create_user("owner")
        self.client.force_authenticate(owner)
        created = self.client.post(url, {}, format="json")
        self.assertEqual(created.status_code, 201)
        session = created.json()
        self.assertTrue(session["created_at"].endswith("+09:00"), session)
        listing = self.client.get(url)
        self.assertEqual(listing.status_code, 200)
        self.assertEqual([item["id"] for item in listing.json()], [session["id"]])
        detail = url + str(session["id"]) + "/"
        mode = BASE + f"conversations/{session['id']}/"
        self.assertEqual(session["reply_mode"], "CHAT")
        changed = self.client.patch(mode, {"reply_mode": "VOICE"}, format="json")
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.json()["reply_mode"], "VOICE")
        self.assertEqual(self.client.get(detail).json()["reply_mode"], "VOICE")
        self.assertEqual(self.client.patch(mode, {"reply_mode": "MP3"}, format="json").status_code, 400)
        with patch.dict("os.environ", {"GMS_KEY": ""}):
            response = self.client.post(detail + "messages/", {"message": "010-1234-5678", "input_mode": "VOICE", "request_type": "ANALYZE"}, format="json")
            self.assertEqual(response.status_code, 201, response.content)
        stored = self.client.get(detail)
        self.assertEqual(stored.status_code, 200)
        messages = stored.json()["messages"]
        self.assertEqual([item["role"] for item in messages], ["user", "assistant"])
        reply = response.json()
        self.assertEqual([item["id"] for item in messages], [reply["user_message_id"], reply["assistant_message_id"]])
        self.assertEqual(messages[0]["content"], "[마스킹]")
        self.assertEqual(messages[1]["content"], reply["answer"])
        self.assertEqual(messages[0]["analysis"]["risk_level"], "unknown")
        self.assertEqual(messages[0]["input_mode"], "VOICE")
        self.assertEqual(messages[1]["input_mode"], "VOICE")
        self.assertNotIn("analysis", messages[1])
        self.assertTrue(Analysis.objects.filter(message_id=messages[0]["id"]).exists())
        self.client.force_authenticate(User.objects.create_user("other"))
        self.assertEqual(self.client.get(url).json(), [])
        missing_id = session["id"] + 1
        for sid, status, error_code in (
            (session["id"], 403, "PERMISSION_DENIED"),
            (missing_id, 404, "NOT_FOUND"),
        ):
            target = f"{url}{sid}/"
            with self.subTest(session_id=sid), patch("finsiren.chat.chat_response") as respond:
                responses = (
                    self.client.get(target),
                    self.client.post(target + "messages/", {"message": "테스트"}, format="json"),
                    self.client.patch(
                        f"{BASE}conversations/{sid}/", {"reply_mode": "CHAT"}, format="json",
                    ),
                    self.client.delete(target),
                )
                for denied in responses:
                    self.assertEqual(denied.status_code, status, denied.content)
                    self.assertEqual(denied.json()["error"]["code"], error_code)
                respond.assert_not_called()
        self.client.force_authenticate(owner)
        deleted = self.client.delete(detail)
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(deleted.content, b"")
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.assertFalse(Message.objects.filter(session_id=session["id"]).exists())
        self.assertFalse(Analysis.objects.filter(message_id=messages[0]["id"]).exists())

    def test_analysis_fields_persist_and_followup_does_not_replace_latest_risk(self):
        owner = User.objects.create_user("analysis-owner")
        self.client.force_authenticate(owner)
        url = BASE + "chat/sessions/"
        created = self.client.post(url, {}, format="json")
        session = created.json()["id"]
        detail = f"{url}{session}/"
        scam_type = Fraud.objects.get(pk=1)
        response_data = {
            "intent": "smishing_analysis", "answer": "공식 앱을 확인하세요.", "sources": [],
            "analysis": {
                "prediction": "suspected_smishing", "risk_level": "high", "risk_score": 85,
                "summary": ["첫 줄", "둘째 줄", "셋째 줄"],
                "requested_action": "정보 입력", "glossary": [{"term": "인증", "meaning": "신원 확인"}],
                "risk_factors": ["입력 요구"], "action_guide": ["공식 앱 확인"],
                "analysis_source": "gms", "url_results": [], "confidence": None,
                "scam_type": scam_type.code,
            },
        }
        with patch("finsiren.chat.chat_response", return_value=response_data):
            posted = self.client.post(detail + "messages/", {
                "message": "확인할 문자입니다.", "request_type": "ANALYZE",
            }, format="json")
        self.assertEqual(posted.status_code, 201)
        self.assertEqual(
            self.client.get(detail).json()["messages"][0]["analysis"],
            {**response_data["analysis"], "scam_type_id": scam_type.pk,
             "recommendations": posted.json()["analysis"]["recommendations"]},
        )
        self.assertEqual(posted.json()["analysis"]["scam_type_id"], scam_type.pk)
        self.assertEqual(Analysis.objects.get(message__session_id=session).scam_type_id, scam_type.pk)
        self.assertEqual(self.client.get(url).json()[0]["risk_score"], 85)

        with patch("finsiren.chat.chat_response", return_value={
            "intent": "fraud_response", "answer": "공식 경로로 확인하세요.", "analysis": None, "sources": [],
        }) as upstream:
            posted = self.client.post(detail + "messages/", {
                "message": "다음은요?", "request_type": "QUESTION", "input_mode": "VOICE",
            }, format="json")
        self.assertEqual(posted.status_code, 201)
        context = upstream.call_args.args[0]
        self.assertEqual(context["input_mode"], "VOICE")
        self.assertEqual(context["request_type"], "QUESTION")
        self.assertEqual(context["previous_analysis"]["summary"], ["첫 줄", "둘째 줄", "셋째 줄"])
        self.assertEqual(len(context["history"]), 2)
        self.assertEqual(self.client.get(url).json()[0]["risk_level"], "high")

    def test_voice(self):
        self.client.force_authenticate(User.objects.create_user("speaker"))
        with patch("ai.speech.transcribe", return_value="안녕"):
            audio = SimpleUploadedFile("sample.wav", b"sample", "audio/wav")
            self.assertEqual(self.client.post(BASE + "voice/stt/", {"audio": audio}).json()["language"], "ko")
        with patch("ai.speech.synthesize", return_value=b"ID3"):
            response = self.client.post(BASE + "voice/tts/", {"text": "안녕"}, format="json", HTTP_ACCEPT="audio/mpeg")
            self.assertEqual(response["Content-Type"], "audio/mpeg")
            self.assertEqual(response.content, b"ID3")

    @patch.dict("os.environ", {"GMS_BASE_URL": "https://gms.invalid/v1", "GMS_KEY": "test"})
    @patch("ai.speech.requests.post")
    def test_speech_gateway(self, post):
        self.client.force_authenticate(User.objects.create_user("gateway-speaker"))
        result = post.return_value
        result.status_code = 200
        result.json.return_value = {"text": "테스트"}
        stt = self.client.post(BASE + "voice/stt/", {
            "audio": SimpleUploadedFile("a.wav", b"sample", "audio/wav"),
        })
        self.assertEqual(stt.status_code, 200)
        self.assertEqual(stt.json(), {"text": "테스트", "language": "ko"})
        self.assertEqual(post.call_args.args[0], "https://gms.invalid/v1/audio/transcriptions")
        self.assertEqual(post.call_args.kwargs["files"]["file"][0], "a.wav")
        result.content = b"ID3"
        result.headers = {"Content-Type": "audio/mpeg"}
        tts = self.client.post(BASE + "voice/tts/", {"text": "테스트"}, format="json")
        self.assertEqual(tts.status_code, 200)
        self.assertEqual(tts.content, b"ID3")
        self.assertEqual(post.call_args.args[0], "https://gms.invalid/v1/audio/speech")
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["speed"], 1.15)
        self.assertIn("친근하고 다정하게", payload["instructions"])
        self.assertIn("위험 경고", payload["instructions"])

    @patch.dict("os.environ", {"GMS_BASE_URL": "https://gms.invalid/v1", "GMS_KEY": "test"})
    @patch("ai.speech.requests.post")
    def test_speech_errors_and_validation(self, post):
        import requests

        self.client.force_authenticate(User.objects.create_user("speech-errors"))
        post.side_effect = requests.Timeout
        response = self.client.post(BASE + "voice/tts/", {"text": "테스트"}, format="json")
        self.assertEqual(response.status_code, 504)
        self.assertEqual(response.json()["error"]["code"], "AI_TIMEOUT")
        post.side_effect = None
        post.return_value.status_code = 429
        self.assertEqual(self.client.post(
            BASE + "voice/tts/", {"text": "테스트"}, format="json",
        ).status_code, 429)
        post.return_value.status_code = 200
        post.return_value.headers = {"Content-Type": "text/html"}
        post.return_value.content = b"invalid audio"
        self.assertEqual(self.client.post(
            BASE + "voice/tts/", {"text": "테스트"}, format="json",
        ).status_code, 502)
        post.reset_mock()
        self.assertEqual(self.client.post(
            BASE + "voice/tts/", {"text": "테스트", "speed": 9}, format="json",
        ).status_code, 400)
        self.assertEqual(self.client.post(
            BASE + "voice/stt/", {"audio": SimpleUploadedFile("big.wav", b"x" * (25 * 1024**2 + 1))},
        ).status_code, 413)
        post.assert_not_called()
