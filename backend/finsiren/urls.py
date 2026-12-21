from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import accounts, chat, views, voice

urlpatterns = [
    path("accounts/signup/", accounts.Signup.as_view()),
    path("accounts/login/", accounts.Login.as_view()),
    path("accounts/logout/", accounts.Logout.as_view()),
    path("accounts/token/refresh/", TokenRefreshView.as_view()),
    path("chat/sessions/", chat.Sessions.as_view()),
    path("chat/sessions/<int:pk>/", chat.SessionDetail.as_view()),
    path("chat/sessions/<int:pk>/messages/", chat.Messages.as_view()),
    path("conversations/<int:pk>/", chat.ConversationMode.as_view()),
    path("voice/stt/", voice.STT.as_view()),
    path("voice/tts/", voice.TTS.as_view()),
    path("faq/", views.FAQView.as_view()),
    path("faq/<int:pk>/", views.FAQView.as_view()),
    path("fraud/", views.FraudView.as_view()),
    path("fraud/<int:pk>/", views.FraudView.as_view()),
    path("finance/", views.FinanceView.as_view()),
    path("finance/<int:pk>/", views.FinanceView.as_view()),
]
