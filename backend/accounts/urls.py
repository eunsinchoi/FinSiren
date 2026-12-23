from django.urls import path

from . import views

urlpatterns = [
    path("signup/", views.Signup.as_view()),
    path("login/", views.Login.as_view()),
    path("logout/", views.Logout.as_view()),
    path("token/refresh/", views.Refresh.as_view()),
    path("me/", views.Me.as_view()),
    path("password/verify/", views.VerifyPassword.as_view()),
]
