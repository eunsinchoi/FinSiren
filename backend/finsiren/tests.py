import re
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import resolve
from fastapi.testclient import TestClient
from rest_framework.test import APITestCase

from ai.main import app

BASE = "/api/v1/finsiren/"
AI = "/internal/v1/finsiren/"


class ContractTests(APITestCase):
    fixtures = ["demo"]

    def test_routes_from_spec(self):
        spec = Path(settings.BASE_DIR).parent / "docs" / "FinSiren_API_명세서.md"
        rows = re.findall(r"\| ((?:AI|API)-\d+) \| [^|]+ \| (GET|POST|DELETE) \| `([^`]+)`", spec.read_text())
        self.assertEqual(len(rows), 22)
        paths = app.openapi()["paths"]
        for code, method, url in rows:
            with self.subTest(code=code):
                if code.startswith("AI-"):
                    self.assertIn(method.lower(), paths[url])
                else:
                    view = resolve(url.replace("{id}", "1")).func.cls
                    self.assertIn(method, view().allowed_methods)

    def test_accounts(self):
        url = BASE + "accounts/"
        credentials = {"username": "tester", "password": "RiverMango1234!"}
        signup = self.client.post(url + "signup/", {
            **credentials, "password_confirm": credentials["password"], "email": "a@example.com"
        }, format="json")
        self.assertEqual(signup.status_code, 201, signup.content)
        self.assertEqual(set(signup.json()), {"id", "username", "email"})
        tokens = self.client.post(url + "login/", credentials, format="json").json()
        data = {"refresh": tokens["refresh"]}
        self.assertEqual(self.client.post(url + "token/refresh/", data, format="json").status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + tokens["access"])
        self.assertEqual(self.client.post(url + "logout/", data, format="json").status_code, 200)
        self.assertEqual(self.client.post(url + "token/refresh/", data, format="json").status_code, 401)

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
        session = self.client.post(url, {}, format="json").json()
        self.assertTrue(session["created_at"].endswith("+09:00"), session)
        detail = url + str(session["id"]) + "/"
        with TestClient(app) as internal, patch("finsiren.client.requests.post", side_effect=lambda url, headers, json, **kw: internal.post(AI + "chat", headers=headers, json=json)):
            response = self.client.post(detail + "messages/", {"message": "010-1234-5678"}, format="json")
            self.assertEqual(response.status_code, 201, response.content)
        messages = self.client.get(detail).json()["messages"]
        self.assertEqual(messages[0]["content"], "[마스킹]")
        self.assertEqual(messages[1]["analysis"]["risk_level"], "unknown")
        self.client.force_authenticate(User.objects.create_user("other"))
        self.assertEqual(self.client.get(url).json(), [])
        self.assertEqual(self.client.delete(detail).status_code, 404)
        self.client.force_authenticate(owner)
        self.assertEqual(self.client.delete(detail).status_code, 204)

    def test_voice(self):
        self.client.force_authenticate(User.objects.create_user("speaker"))
        with patch("finsiren.voice.call_ai", return_value={"text": "안녕", "language": "ko"}):
            audio = SimpleUploadedFile("sample.wav", b"sample", "audio/wav")
            self.assertEqual(self.client.post(BASE + "voice/stt/", {"audio": audio}).json()["language"], "ko")
        with patch("finsiren.voice.call_ai", return_value=b"ID3"):
            response = self.client.post(BASE + "voice/tts/", {"text": "안녕"}, format="json", HTTP_ACCEPT="audio/mpeg")
            self.assertEqual(response["Content-Type"], "audio/mpeg")
            self.assertEqual(response.content, b"ID3")

    def test_internal_auth(self):
        with TestClient(app) as client:
            self.assertEqual(client.post(AI + "chat", json={}).status_code, 401)

    @patch.dict("os.environ", {"GMS_BASE_URL": "https://gms.invalid/v1", "GMS_KEY": "test", "AI_SERVICE_TOKEN": "test"})
    @patch("ai.speech.requests.post")
    def test_speech_gateway(self, post):
        result = post.return_value
        result.status_code = 200
        result.json.return_value = {"text": "테스트"}
        with TestClient(app, headers={"Authorization": "Bearer test"}) as client:
            stt = client.post(AI + "speech/stt", files={"audio": ("a.wav", b"sample", "audio/wav")})
            self.assertEqual(stt.json(), {"text": "테스트", "language": "ko"})
            self.assertEqual(post.call_args.args[0], "https://gms.invalid/v1/audio/transcriptions")
            result.content = b"ID3"
            result.headers = {"Content-Type": "audio/mpeg"}
            tts = client.post(AI + "speech/tts", json={"text": "테스트"})
            self.assertEqual(tts.content, b"ID3")
            self.assertEqual(post.call_args.args[0], "https://gms.invalid/v1/audio/speech")
