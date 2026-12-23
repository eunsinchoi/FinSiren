import time
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from finsiren.models import Analysis, Comment, Message, Post, PostLike, Session

User = get_user_model()
BASE = "/api/v1/finsiren/accounts/"


class MyPageTests(APITestCase):
    password = "RiverMango1234!"

    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user(
            "mypage-owner", password=self.password, nickname="회원", age_group="60대", easy_mode=True,
        )
        self.other = User.objects.create_user("mypage-other", password=self.password)
        self.tokens = self.login(self.owner.username)

    def login(self, username, password=None):
        self.client.credentials()
        response = self.client.post(BASE + "login/", {
            "username": username, "password": password or self.password,
        }, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        tokens = response.json()
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + tokens["access"])
        return tokens

    def verify(self):
        response = self.client.post(BASE + "password/verify/", {"password": self.password}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        token = response.json()["verification_token"]
        self.assertEqual(response.json()["expires_in"], 600)
        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer " + self.tokens["access"],
            HTTP_X_PASSWORD_VERIFICATION=token,
        )
        return token

    def test_login_and_password_verification_are_required(self):
        self.client.credentials()
        for method, path, body in (
            ("post", "password/verify/", {"password": self.password}),
            ("get", "me/", None), ("patch", "me/", {"nickname": "변경"}),
            ("delete", "me/", {"confirm": True}),
        ):
            with self.subTest(method=method):
                self.assertEqual(getattr(self.client, method)(BASE + path, body, format="json").status_code, 401)
        self.tokens = self.login(self.owner.username)
        wrong = self.client.post(BASE + "password/verify/", {"password": "wrong"}, format="json")
        self.assertEqual(wrong.status_code, 400)
        self.assertEqual(wrong.json()["error"]["code"], "INVALID_PASSWORD")
        for method, body in (("patch", {"nickname": "변경"}), ("delete", {"confirm": True})):
            self.assertEqual(getattr(self.client, method)(BASE + "me/", body, format="json").status_code, 403)
        self.assertEqual(self.client.patch(BASE + "me/", {"nickname": "우회"}, format="json").status_code, 403)
        self.assertEqual(self.client.patch(BASE + "me/", {"easy_mode": False}, format="json").status_code, 200)
        self.assertEqual(self.client.get(BASE + "me/").status_code, 200)
        self.assertEqual(self.client.get(BASE + "profile/").status_code, 404)

    def test_verification_cannot_be_used_by_another_user_or_after_expiry(self):
        token = self.verify()
        other_tokens = self.login(self.other.username)
        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer " + other_tokens["access"],
            HTTP_X_PASSWORD_VERIFICATION=token,
        )
        self.assertEqual(self.client.patch(BASE + "me/", {"nickname": "차단 확인"}, format="json").status_code, 403)
        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer " + self.tokens["access"],
            HTTP_X_PASSWORD_VERIFICATION=token + "x",
        )
        self.assertEqual(self.client.patch(BASE + "me/", {"nickname": "차단 확인"}, format="json").status_code, 403)
        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer " + self.tokens["access"],
            HTTP_X_PASSWORD_VERIFICATION=token,
        )
        with patch("django.core.signing.time.time", return_value=time.time() + 601):
            expired = self.client.patch(BASE + "me/", {"nickname": "만료 확인"}, format="json")
        self.assertEqual(expired.status_code, 403)
        self.assertEqual(expired.json()["error"]["code"], "PASSWORD_VERIFICATION_EXPIRED")

    def test_profile_reads_and_updates_signup_fields_without_password_leak(self):
        self.verify()
        read = self.client.get(BASE + "me/")
        self.assertEqual(read.status_code, 200)
        self.assertEqual(set(read.json()), {"id", "username", "nickname", "age_group", "easy_mode"})
        updated = self.client.patch(BASE + "me/", {
            "username": "renamed-owner", "nickname": "변경한 이름", "age_group": "50대",
            "is_staff": True, "token_version": 999, "id": self.other.pk,
        }, format="json")
        self.assertEqual(updated.status_code, 200, updated.content)
        self.assertFalse(updated.json()["reauthentication_required"])
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.username, "renamed-owner")
        self.assertEqual(self.owner.nickname, "변경한 이름")
        self.assertEqual(self.owner.age_group, "50대")
        self.assertTrue(self.owner.easy_mode)
        self.assertFalse(self.owner.is_staff)
        self.assertEqual(self.owner.token_version, 0)
        self.assertEqual(updated.json()["id"], self.owner.pk)

    def test_invalid_profile_updates_leave_existing_account_unchanged(self):
        self.verify()
        for body in (
            {"username": self.other.username}, {"nickname": ""},
            {"age_group": "미정"}, {"new_password": "GoodOther1234!", "new_password_confirm": "different"},
            {"new_password_confirm": "GoodOther1234!"},
            {"username": "must-not-save", "new_password": "123", "new_password_confirm": "123"},
        ):
            with self.subTest(body=body):
                self.assertEqual(self.client.patch(BASE + "me/", body, format="json").status_code, 400)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.username, "mypage-owner")
        self.assertEqual(self.owner.token_version, 0)
        self.assertTrue(self.owner.check_password(self.password))

    def test_password_change_revokes_all_old_tokens_and_requires_new_login(self):
        proof = self.verify()
        legacy = RefreshToken.for_user(self.owner)
        self.assertNotIn("token_version", legacy)
        old_accesses = [self.tokens["access"], str(legacy.access_token)]
        old_refreshes = [self.tokens["refresh"], str(legacy)]
        new_password = "FreshCedar9876!"
        result = self.client.patch(BASE + "me/", {
            "new_password": new_password, "new_password_confirm": new_password,
        }, format="json")
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.json()["reauthentication_required"])
        for access in old_accesses:
            self.client.credentials(HTTP_AUTHORIZATION="Bearer " + access)
            self.assertEqual(self.client.get(BASE + "me/").status_code, 401)
        self.client.credentials()
        for refresh in old_refreshes:
            self.assertEqual(self.client.post(BASE + "token/refresh/", {"refresh": refresh}, format="json").status_code, 401)
        self.assertEqual(self.client.post(BASE + "login/", {
            "username": self.owner.username, "password": self.password,
        }, format="json").status_code, 401)
        fresh = self.login(self.owner.username, new_password)
        self.assertEqual(self.client.get(BASE + "me/").status_code, 200)
        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer " + fresh["access"], HTTP_X_PASSWORD_VERIFICATION=proof,
        )
        self.assertEqual(self.client.patch(BASE + "me/", {"nickname": "차단 확인"}, format="json").status_code, 403)

    def test_existing_tokens_remain_usable_before_password_change(self):
        legacy = RefreshToken.for_user(self.owner)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + str(legacy.access_token))
        self.assertEqual(self.client.get(BASE + "me/").status_code, 200)
        self.client.credentials()
        self.assertEqual(self.client.post(BASE + "token/refresh/", {"refresh": str(legacy)}, format="json").status_code, 200)

    def test_withdrawal_requires_confirmation_and_deletes_related_data(self):
        self.verify()
        conversation = Session.objects.create(owner=self.owner)
        message = Message.objects.create(session=conversation, role="user", content="대화")
        analysis = Analysis.objects.create(message=message, risk_level="unknown")
        own_post = Post.objects.create(user=self.owner, category="HELP", title="내 글", content="내용")
        other_post = Post.objects.create(user=self.other, category="HELP", title="다른 글", content="내용")
        own_comment = Comment.objects.create(user=self.owner, post=other_post, content="내 댓글")
        nested_comment = Comment.objects.create(user=self.other, post=own_post, content="답글")
        like = PostLike.objects.create(user=self.owner, post=other_post)
        for body in ({}, {"confirm": False}):
            self.assertEqual(self.client.delete(BASE + "me/", body, format="json").status_code, 400)
        response = self.client.delete(BASE + "me/", {"confirm": True}, format="json")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.owner.pk).exists())
        for model, pk in (
            (Session, conversation.pk), (Message, message.pk), (Analysis, analysis.pk),
            (Post, own_post.pk), (Comment, own_comment.pk), (Comment, nested_comment.pk), (PostLike, like.pk),
        ):
            self.assertFalse(model.objects.filter(pk=pk).exists())
        self.assertTrue(User.objects.filter(pk=self.other.pk).exists())
        self.assertTrue(Post.objects.filter(pk=other_post.pk).exists())
        self.assertEqual(self.client.get(BASE + "me/").status_code, 401)
        self.client.credentials()
        self.assertEqual(self.client.post(BASE + "token/refresh/", {
            "refresh": self.tokens["refresh"],
        }, format="json").status_code, 401)

    def test_password_verification_is_rate_limited(self):
        for _ in range(5):
            response = self.client.post(BASE + "password/verify/", {"password": "wrong"}, format="json")
            self.assertEqual(response.status_code, 400)
        response = self.client.post(BASE + "password/verify/", {"password": "wrong"}, format="json")
        self.assertEqual(response.status_code, 429)

    @override_settings(CORS_ALLOWED_ORIGINS=["https://example.netlify.app"])
    def test_cors_allows_password_verification_header(self):
        response = self.client.options(
            BASE + "me/", HTTP_ORIGIN="https://example.netlify.app",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="PATCH",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization,content-type,x-password-verification",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("x-password-verification", response["access-control-allow-headers"])
