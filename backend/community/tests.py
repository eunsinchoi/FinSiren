from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from finsiren.models import Comment, Post, PostLike


class CommunityTests(APITestCase):
    fixtures = ["demo"]
    posts = "/api/v1/finsiren/community/posts/"

    def setUp(self):
        user_model = get_user_model()
        self.author = user_model.objects.create_user("author", nickname="글쓴이")
        self.reader = user_model.objects.create_user("reader", nickname="독자")
        self.post = Post.objects.create(
            user=self.author, category=Post.Category.HELP, title="기존 글", content="기존 내용",
        )
        self.detail = f"{self.posts}{self.post.pk}/"
        self.comments = self.detail + "comments/"
        self.like = self.detail + "like/"

    def test_login_required(self):
        comment = Comment.objects.create(post=self.post, user=self.author, content="기존 댓글")
        for method, path in (
            ("get", self.posts), ("post", self.posts), ("get", self.detail),
            ("patch", self.detail), ("delete", self.detail), ("get", self.comments),
            ("post", self.comments), ("patch", f"{self.comments}{comment.pk}/"),
            ("delete", f"{self.comments}{comment.pk}/"),
            ("put", self.like), ("delete", self.like),
        ):
            with self.subTest(method=method, path=path):
                self.assertEqual(getattr(self.client, method)(path).status_code, 401)

    def test_posts_mask_before_save_and_filter(self):
        self.client.force_authenticate(self.author)
        url = "https://example.invalid/123456789"
        response = self.client.post(self.posts, {
            "title": "연락처 (010) 1234-5678",
            "content": f"카드 4111-1111-1111-1111 / 메일 test@example.invalid / 링크 {url}",
            "category": "ALERT", "scam_type": "scam-1", "user": self.reader.pk,
        }, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        item = response.json()
        post = Post.objects.get(pk=item["id"])
        self.assertEqual(post.user_id, self.author.pk)
        self.assertEqual(post.title, "연락처 [마스킹]")
        self.assertEqual(post.content, f"카드 [마스킹] / 메일 [마스킹] / 링크 {url}")
        self.assertEqual(item["author"], {"id": self.author.pk, "nickname": "글쓴이"})

        listed = self.client.get(self.posts, {"category": "ALERT", "scam_type": "scam-1"})
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([entry["id"] for entry in listed.json()["results"]], [post.pk])
        self.assertEqual(self.client.get(self.posts, {"category": "bad"}).status_code, 400)
        self.assertEqual(self.client.post(self.posts, {
            "title": "글", "content": "내용", "category": "HELP", "scam_type": "not-found",
        }, format="json").status_code, 400)

    def test_only_post_author_can_edit_or_delete(self):
        self.client.force_authenticate(self.reader)
        self.assertEqual(self.client.get(self.detail).status_code, 200)
        self.assertEqual(self.client.patch(self.detail, {"title": "새 제목"}).status_code, 403)
        self.assertEqual(self.client.delete(self.detail).status_code, 403)

        self.client.force_authenticate(self.author)
        updated = self.client.patch(self.detail, {"content": "계좌 123-456-789012"}, format="json")
        self.assertEqual(updated.status_code, 200)
        self.post.refresh_from_db()
        self.assertEqual(self.post.content, "계좌 [마스킹]")
        self.assertEqual(self.post.title, "기존 글")
        self.assertEqual(self.client.delete(self.detail).status_code, 204)
        self.assertEqual(self.client.get(self.detail).status_code, 404)

    def test_only_authenticated_detail_get_increments_view_count(self):
        self.assertEqual(self.client.get(self.detail).status_code, 401)
        self.client.force_authenticate(self.reader)

        listing = self.client.get(self.posts).json()["results"]
        self.assertEqual(listing[0]["view_count"], 0)
        self.assertEqual(self.client.head(self.detail).status_code, 200)

        for expected in (1, 2):
            opened = self.client.get(self.detail)
            self.assertEqual(opened.status_code, 200)
            self.assertEqual(opened.json()["view_count"], expected)
        self.assertEqual(self.client.get(self.posts).json()["results"][0]["view_count"], 2)

        self.client.force_authenticate(self.author)
        edited = self.client.patch(self.detail, {"title": "수정", "view_count": 999}, format="json")
        self.assertEqual(edited.status_code, 200)
        self.assertEqual(edited.json()["view_count"], 2)
        self.post.refresh_from_db()
        self.assertEqual(self.post.view_count, 2)

    def test_comments_mask_and_can_only_be_deleted_by_their_author(self):
        self.client.force_authenticate(self.reader)
        created = self.client.post(self.comments, {"content": "전화 010.1234.5678"}, format="json")
        self.assertEqual(created.status_code, 201)
        comment_id = created.json()["id"]
        self.assertEqual(Comment.objects.get(pk=comment_id).content, "전화 [마스킹]")
        self.assertEqual(self.client.get(self.comments).json()["results"][0]["id"], comment_id)
        self.assertEqual(self.client.get(self.detail).json()["comment_count"], 1)

        comment_path = f"{self.comments}{comment_id}/"
        self.client.force_authenticate(self.author)
        self.assertEqual(self.client.delete(comment_path).status_code, 403)
        self.client.force_authenticate(self.reader)
        self.assertEqual(self.client.delete(f"{self.posts}999999/comments/{comment_id}/").status_code, 404)
        self.assertEqual(self.client.delete(comment_path).status_code, 204)
        self.assertFalse(Comment.objects.filter(pk=comment_id).exists())

    def test_like_registration_and_removal_are_idempotent(self):
        self.client.force_authenticate(self.reader)
        for _ in range(2):
            response = self.client.put(self.like)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"liked": True, "like_count": 1})
        self.assertEqual(PostLike.objects.filter(post=self.post).count(), 1)
        self.assertTrue(self.client.get(self.detail).json()["liked"])

        self.client.force_authenticate(self.author)
        self.assertFalse(self.client.get(self.detail).json()["liked"])
        self.assertEqual(self.client.put(self.like).json(), {"liked": True, "like_count": 2})
        for _ in range(2):
            self.assertEqual(self.client.delete(self.like).json(), {"liked": False, "like_count": 1})
        self.assertTrue(PostLike.objects.filter(post=self.post, user=self.reader).exists())
        self.assertEqual(self.client.delete(self.detail).status_code, 204)
        self.assertFalse(PostLike.objects.filter(post=self.post).exists())

    def test_post_edit_flag_tracks_actual_changes_and_cannot_be_overridden(self):
        self.client.force_authenticate(self.author)
        self.assertFalse(self.client.get(self.detail).json()["is_edited"])
        unchanged = self.client.patch(self.detail, {
            "title": self.post.title, "is_edited": True,
        }, format="json")
        self.assertEqual(unchanged.status_code, 200)
        self.assertFalse(unchanged.json()["is_edited"])
        changed = self.client.patch(self.detail, {"title": "수정 제목"}, format="json")
        self.assertTrue(changed.json()["is_edited"])
        reverted = self.client.patch(self.detail, {
            "title": "기존 글", "is_edited": False,
        }, format="json")
        self.assertTrue(reverted.json()["is_edited"])
        self.assertTrue(self.client.get(self.posts).json()["results"][0]["is_edited"])

    def test_comment_edit_permissions_masking_and_flag(self):
        self.client.force_authenticate(self.reader)
        created = self.client.post(self.comments, {"content": "전화 010-1234-5678"}, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertFalse(created.json()["is_edited"])
        path = f'{self.comments}{created.json()["id"]}/'
        unchanged = self.client.patch(path, {
            "content": "전화 010-9999-8888", "is_edited": True,
        }, format="json")
        self.assertEqual(unchanged.status_code, 200)
        self.assertFalse(unchanged.json()["is_edited"])

        self.client.force_authenticate(self.author)
        self.assertEqual(self.client.patch(path, {"content": "다른 내용"}).status_code, 403)
        self.client.force_authenticate(self.reader)
        self.assertEqual(self.client.patch(
            f'{self.posts}999999/comments/{created.json()["id"]}/', {"content": "내용"},
        ).status_code, 404)
        self.assertEqual(self.client.patch(path, {"content": ""}, format="json").status_code, 400)
        edited = self.client.patch(path, {"content": "수정 연락처 010-7777-8888"}, format="json")
        self.assertEqual(edited.status_code, 200)
        self.assertEqual(edited.json()["content"], "수정 연락처 [마스킹]")
        self.assertTrue(edited.json()["is_edited"])
        repeated = self.client.patch(path, {"is_edited": False}, format="json")
        self.assertTrue(repeated.json()["is_edited"])
        listed = self.client.get(self.comments).json()["results"][0]
        self.assertTrue(listed["is_edited"])
        self.assertEqual(listed["author"]["id"], self.reader.pk)
