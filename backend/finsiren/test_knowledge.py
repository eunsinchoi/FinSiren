from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .knowledge import retrieve_knowledge
from .models import FAQ, Fraud, Message, Session


class KnowledgeTests(APITestCase):
    def setUp(self):
        self.faq = FAQ.objects.create(
            question="문자 속 링크를 이미 눌렀어요.",
            answer="앱 설치나 정보 입력을 했는지 확인하세요.",
        )
        self.fraud = Fraud.objects.create(
            code="family", title="가족 사칭",
            summary="가족을 사칭해 송금을 요구합니다.",
            prevention="기존에 알던 번호로 가족에게 확인하세요.",
            response_guide="돈을 보냈다면 금융회사에 지급정지를 요청하세요.",
            source_url="https://example.com/official-guidance",
        )

    def test_retrieval_selects_relevant_guidance_and_excludes_unrelated_query(self):
        matches = retrieve_knowledge("문자 속 링크를 이미 눌렀어요")
        self.assertEqual(matches[0]["id"], f"faq-{self.faq.pk}")
        self.assertLessEqual(len(matches), 3)
        self.assertEqual(retrieve_knowledge("오늘 날씨 어때요"), [])
        related = retrieve_knowledge("가족이 돈을 보내 달라고 해요")
        self.assertTrue(any(item["id"] == f"fraud-{self.fraud.pk}" for item in related))

    def test_knowledge_reaches_ai_service_and_sources_are_saved(self):
        owner = get_user_model().objects.create_user("knowledge-user")
        session = Session.objects.create(owner=owner)
        self.client.force_authenticate(owner)
        sources = [{"title": self.faq.question, "url": f"/api/v1/finsiren/faq/{self.faq.pk}/"}]
        with patch("finsiren.chat.chat_response", return_value={
            "intent": "fraud_response", "answer": "앱도 설치하셨나요?",
            "analysis": None, "sources": sources, "answer_source": "gms",
        }) as upstream:
            response = self.client.post(
                f"/api/v1/finsiren/chat/sessions/{session.pk}/messages/",
                {"message": "문자 속 링크를 이미 눌렀어요", "request_type": "QUESTION"},
                format="json",
            )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(upstream.call_args.args[0]["knowledge"][0]["id"], f"faq-{self.faq.pk}")
        self.assertEqual(response.json()["sources"], sources)
        self.assertEqual(Message.objects.get(session=session, role="assistant").sources, sources)
