from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from finsiren.models import AnalysisRecommendation, Fraud, ScamSample, Session


class RecommendationTests(APITestCase):
    base = "/api/v1/finsiren/chat/sessions/"

    def setUp(self):
        self.owner = get_user_model().objects.create_user("rec-owner")
        self.other = get_user_model().objects.create_user("rec-other")
        self.session = Session.objects.create(owner=self.owner)
        self.detail = f"{self.base}{self.session.pk}/"
        self.client.force_authenticate(self.owner)
        for code, title, text in (
            ("delivery", "택배 배송 사칭", "택배 배송 주소 오류 주소지 수정 배송 지연"),
            ("loan", "대출 금리 사칭", "대출 금융 금리 보증료"),
            ("parcel", "택배 반송 사칭", "택배 주소지 수정 배송 반송"),
            ("courier", "배송 업체 사칭", "배송 주소 오류 수정"),
            ("package", "배송 문자 사칭", "택배 배송 주소 변경"),
        ):
            item = Fraud.objects.create(
                code=code, title=title, category="smishing", summary=title, description=text,
                prevention="공식 확인", response_guide="신고", source="검증",
                source_url="https://example.com/",
            )
            ScamSample.objects.create(scam_type=item, sample_text=text)

    def post_message(self, message, risk_level):
        with patch("finsiren.chat.chat_response", return_value={
            "intent": "smishing_analysis", "answer": "공식 경로에서 확인하세요.", "sources": [],
            "analysis": {"risk_level": risk_level, "risk_score": 55, "prediction": "unknown"},
        }):
            response = self.client.post(self.detail + "messages/", {"message": message}, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()["analysis"]["recommendations"]

    def test_ranking_is_saved_returned_and_limited_to_three(self):
        recommendations = self.post_message("택배 배송 주소 오류입니다. 주소지 수정을 요청받았어요.", "medium")
        self.assertEqual(len(recommendations), 3)
        self.assertEqual(recommendations[0]["scam_type"], "delivery")
        self.assertNotIn("loan", {item["scam_type"] for item in recommendations})
        scores = [item["score"] for item in recommendations]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(all(0 < score <= 1 for score in scores))
        messages = self.client.get(self.detail).json()["messages"]
        self.assertEqual(messages[0]["analysis"]["recommendations"], recommendations)
        self.assertEqual(AnalysisRecommendation.objects.count(), 3)

    def test_unknown_or_unrelated_messages_do_not_get_recommendations(self):
        self.assertEqual(self.post_message("택배 배송 안내입니다.", "unknown"), [])
        self.assertEqual(self.post_message("오늘은 등산하기 좋은 날씨입니다.", "medium"), [])

    def test_generic_message_words_do_not_recommend_a_wedding_invitation(self):
        wedding = Fraud.objects.create(
            code="wedding", title="청첩장 위장", category="smishing",
            summary="모바일 청첩장을 확인해 주세요.",
            description="[웹발신] 결혼식에 초대합니다. 청첩장을 확인해 주세요.",
        )
        message = "[웹발신] 결제 정보에 문제가 있습니다. 링크를 확인해 주세요."
        self.assertEqual(self.post_message(message, "medium"), [])

        result = self.post_message("[웹발신] 모바일 청첩장을 확인해 주세요.", "medium")
        self.assertEqual([item["scam_type"] for item in result], [wedding.code])

    def test_click_is_scoped_to_owned_session_and_is_idempotent(self):
        first = self.post_message("택배 배송 주소 오류입니다.", "medium")[0]
        url = f"{self.detail}recommendations/{first['id']}/click/"
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.post(url).status_code, 401)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertFalse(AnalysisRecommendation.objects.get(pk=first["id"]).is_clicked)

        self.client.force_authenticate(self.owner)
        other_session = Session.objects.create(owner=self.owner)
        wrong_url = f"{self.base}{other_session.pk}/recommendations/{first['id']}/click/"
        self.assertEqual(self.client.post(wrong_url).status_code, 404)
        for _ in range(2):
            clicked = self.client.post(url)
            self.assertEqual(clicked.status_code, 200)
            self.assertEqual(clicked.json(), {"id": first["id"], "is_clicked": True})
        self.assertTrue(self.client.get(self.detail).json()["messages"][0]["analysis"]["recommendations"][0]["is_clicked"])
