from django.urls import path

from . import views

urlpatterns = [
    path("posts/", views.PostList.as_view()),
    path("posts/<int:pk>/", views.PostDetail.as_view()),
    path("posts/<int:post_pk>/comments/", views.CommentList.as_view()),
    path("posts/<int:post_pk>/comments/<int:pk>/", views.CommentDetail.as_view()),
    path("posts/<int:pk>/like/", views.PostLikeDetail.as_view()),
]
