from django.utils.timezone import localtime
import re
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .client import call_ai
from .models import Session


def mask(text):
    return re.sub(r"[\w.+-]+@[\w.-]+|\d(?:[ -]?\d){5,}", "[마스킹]", text)


class SessionInput(serializers.Serializer):
    title = serializers.CharField(max_length=200, default="새로운 대화")


class MessageInput(serializers.Serializer):
    message = serializers.CharField()


class Sessions(APIView):
    def get(self, request):
        rows = Session.objects.filter(owner=request.user).order_by("-updated_at")
        return Response([{"id": s.pk, "title": s.title, "updated_at": localtime(s.updated_at)} for s in rows])

    def post(self, request):
        data = SessionInput(data=request.data)
        data.is_valid(raise_exception=True)
        row = Session.objects.create(owner=request.user, title=mask(data.validated_data["title"]))
        return Response({"id": row.pk, "title": row.title, "created_at": localtime(row.created_at)}, status=201)


def owned_session(request, pk):
    return get_object_or_404(Session, owner=request.user, pk=pk)


class SessionDetail(APIView):
    def get(self, request, pk):
        row = owned_session(request, pk)
        messages = []
        for msg in row.messages.order_by("id"):
            item = {"id": msg.pk, "role": msg.role, "content": msg.content}
            if msg.role == "assistant":
                item.update(analysis=msg.analysis, sources=msg.sources)
            messages.append(item)
        return Response({"id": pk, "title": row.title, "messages": messages})

    def delete(self, request, pk):
        owned_session(request, pk).delete()
        return Response(status=204)


class Messages(APIView):
    def post(self, request, pk):
        row = owned_session(request, pk)
        data = MessageInput(data=request.data)
        data.is_valid(raise_exception=True)
        message = mask(data.validated_data["message"])
        history = list(row.messages.order_by("-id").values("role", "content")[:20])
        reply = call_ai("chat", json={"message": message, "history": history[::-1]})
        with transaction.atomic():
            row = owned_session(request, pk)
            user = row.messages.create(role="user", content=message)
            assistant = row.messages.create(
                role="assistant", content=reply["answer"],
                analysis=reply["analysis"], sources=reply["sources"],
            )
            row.save(update_fields=["updated_at"])
        return Response({
            "user_message_id": user.pk, "assistant_message_id": assistant.pk,
            **reply, "created_at": localtime(assistant.created_at),
        }, status=201)
