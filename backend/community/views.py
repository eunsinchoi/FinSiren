from django.db.models import Count, Exists, F, OuterRef
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from finsiren.models import Comment, Post, PostLike

from .serializers import CommentSerializer, PostFilters, PostSerializer


class CommunityPagination(PageNumberPagination):
    page_size = 10


class IsAuthorOrReadOnly(BasePermission):
    message = "작성자만 수정하거나 삭제할 수 있습니다."

    def has_object_permission(self, request, view, obj):
        return request.method in SAFE_METHODS or request.user.pk == obj.user_id


class PostQueryset:
    serializer_class = PostSerializer

    def get_queryset(self):
        user_likes = PostLike.objects.filter(post_id=OuterRef("pk"), user=self.request.user)
        return Post.objects.select_related("user", "scam_type").annotate(
            like_count=Count("likes", distinct=True),
            comment_count=Count("comments", distinct=True),
            liked=Exists(user_likes),
        ).order_by("-created_at", "-pk")


class PostList(PostQueryset, generics.ListCreateAPIView):
    pagination_class = CommunityPagination

    def get_queryset(self):
        filters = PostFilters(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        query = filters.validated_data
        posts = super().get_queryset()
        if "category" in query:
            posts = posts.filter(category=query["category"])
        if "scam_type" in query:
            posts = posts.filter(scam_type__code=query["scam_type"])
        return posts

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class PostDetail(PostQueryset, generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsAuthorOrReadOnly]
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def retrieve(self, request, *args, **kwargs):
        post = self.get_object()
        if request.method == "GET":
            rows = Post.objects.filter(pk=post.pk)
            rows.update(view_count=F("view_count") + 1)
            post.view_count = get_object_or_404(rows.values_list("view_count", flat=True))
        return Response(self.get_serializer(post).data)


class CommentList(generics.ListCreateAPIView):
    serializer_class = CommentSerializer
    pagination_class = CommunityPagination

    def get_queryset(self):
        post = get_object_or_404(Post.objects.only("id"), pk=self.kwargs["post_pk"])
        return post.comments.select_related("user").order_by("created_at", "pk")

    def perform_create(self, serializer):
        post = get_object_or_404(Post.objects.only("id"), pk=self.kwargs["post_pk"])
        serializer.save(post=post, user=self.request.user)


class CommentDetail(generics.UpdateAPIView, generics.DestroyAPIView):
    serializer_class = CommentSerializer
    http_method_names = ["patch", "delete", "options"]
    permission_classes = [IsAuthenticated, IsAuthorOrReadOnly]

    def get_queryset(self):
        return Comment.objects.filter(post_id=self.kwargs["post_pk"])


class PostLikeDetail(APIView):
    def put(self, request, pk):
        post = get_object_or_404(Post.objects.only("id"), pk=pk)
        PostLike.objects.get_or_create(post=post, user=request.user)
        return Response({"liked": True, "like_count": post.likes.count()})

    def delete(self, request, pk):
        post = get_object_or_404(Post.objects.only("id"), pk=pk)
        post.likes.filter(user=request.user).delete()
        return Response({"liked": False, "like_count": post.likes.count()})
