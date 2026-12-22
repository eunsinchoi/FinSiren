from django.urls import include, path
from . import chat, views, voice

urlpatterns = [
    path("accounts/", include("accounts.urls")),
    path("community/", include("community.urls")),
    path("chat/sessions/", chat.Sessions.as_view()),
    path("chat/sessions/<int:pk>/", chat.SessionDetail.as_view()),
    path("chat/sessions/<int:pk>/messages/", chat.Messages.as_view()),
    path(
        "chat/sessions/<int:pk>/recommendations/<int:recommendation_id>/click/",
        chat.RecommendationClick.as_view(),
    ),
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
