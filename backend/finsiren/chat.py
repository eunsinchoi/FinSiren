from django.utils.timezone import localtime
from django.db import transaction
from django.db.models import OuterRef, Prefetch, Subquery
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from .analysis import analysis_response, save_analysis
from .knowledge import retrieve_knowledge
from ai.service import chat_response
from .masking import mask_personal_information, mentions_representative_number
from .models import Analysis, AnalysisRecommendation, Fraud, Message, Session
from .recommendations import ordered_recommendations, recommendation_payload


class ReplyModeInput(serializers.Serializer):
    reply_mode = serializers.ChoiceField(choices=Session.ReplyMode.choices)


class SessionInput(ReplyModeInput):
    title = serializers.CharField(max_length=100, default="새로운 대화")
    reply_mode = serializers.ChoiceField(choices=Session.ReplyMode.choices, default=Session.ReplyMode.CHAT)


class MessageInput(serializers.Serializer):
    message = serializers.CharField(max_length=4000)
    request_type = serializers.ChoiceField(choices=['AUTO', 'ANALYZE', 'QUESTION'], default='AUTO')
    input_mode = serializers.ChoiceField(choices=Message.InputMode.choices, default=Message.InputMode.TEXT)


class Sessions(APIView):
    def get(self, request):
        latest = Analysis.objects.filter(message__session_id=OuterRef("pk")).order_by("-message_id")
        rows = Session.objects.filter(owner=request.user).annotate(
            risk_level=Subquery(latest.values("risk_level")[:1]),
            risk_score=Subquery(latest.values("risk_score")[:1]),
        ).order_by("-updated_at", "-id")
        return Response([
            {"id": row.pk, "title": row.title, "reply_mode": row.reply_mode,
             "risk_level": row.risk_level, "risk_score": row.risk_score,
             "updated_at": localtime(row.updated_at)}
            for row in rows
        ])

    def post(self, request):
        data = SessionInput(data=request.data)
        data.is_valid(raise_exception=True)
        row = Session.objects.create(
            owner=request.user,
            title=mask_personal_information(data.validated_data["title"]),
            reply_mode=data.validated_data["reply_mode"],
        )
        return Response({
            "id": row.pk, "title": row.title, "reply_mode": row.reply_mode,
            "created_at": localtime(row.created_at),
        }, status=201)


def owned_session(request, pk):
    row = get_object_or_404(Session, pk=pk)
    if row.owner_id != request.user.pk:
        raise PermissionDenied("이 대화에 접근할 권한이 없습니다.")
    return row


class SessionDetail(APIView):
    def get(self, request, pk):
        row = owned_session(request, pk)
        messages = []
        rows = row.messages.select_related("result__scam_type").prefetch_related(
            "result__detected_urls",
            Prefetch("result__recommendations", queryset=ordered_recommendations()),
        ).order_by("id")
        for msg in rows:
            item = {"id": msg.pk, "role": msg.role, "content": msg.content, "input_mode": msg.input_mode}
            if msg.role == "user":
                result = getattr(msg, "result", None)
                item["analysis"] = analysis_response(result) if result else None
            else:
                item["sources"] = msg.sources
            messages.append(item)
        return Response({"id": pk, "title": row.title, "reply_mode": row.reply_mode, "messages": messages})

    def delete(self, request, pk):
        owned_session(request, pk).delete()
        return Response(status=204)


class ConversationMode(APIView):
    def patch(self, request, pk):
        row = owned_session(request, pk)
        data = ReplyModeInput(data=request.data)
        data.is_valid(raise_exception=True)
        row.reply_mode = data.validated_data["reply_mode"]
        row.save(update_fields=["reply_mode", "updated_at"])
        return Response({"id": row.pk, "reply_mode": row.reply_mode})


class Messages(APIView):
    def post(self, request, pk):
        row = owned_session(request, pk)
        data = MessageInput(data=request.data)
        data.is_valid(raise_exception=True)
        raw_message = data.validated_data["message"]
        message = mask_personal_information(raw_message)
        history = list(row.messages.order_by("-id").values("role", "content")[:20])
        previous = Analysis.objects.filter(message__session=row).order_by("-message_id").first()
        context = {
            "summary": previous.summary.splitlines()[:3],
            "risk_level": previous.risk_level,
            "risk_score": previous.risk_score,
            "action_guide": previous.action_guide[:6],
            "requested_action": previous.requested_action,
            "risk_factors": previous.red_flags[:8],
        } if previous else None
        scam_types = dict(Fraud.objects.order_by("code").values_list("code", "title")[:200])
        reply = chat_response({
            "message": message,
            "history": [
                {**turn, "content": mask_personal_information(turn["content"])}
                for turn in reversed(history)
            ],
            "request_type": data.validated_data["request_type"],
            "input_mode": data.validated_data["input_mode"],
            "previous_analysis": context,
            "knowledge": retrieve_knowledge(message, context["summary"] if context else ())
                if data.validated_data["request_type"] != "ANALYZE" else [],
            "age_group": request.user.age_group,
            "scam_type_codes": list(scam_types),
            "scam_type_names": scam_types,
            "representative_number": mentions_representative_number(raw_message),
        })
        with transaction.atomic():
            row = owned_session(request, pk)
            input_mode = data.validated_data["input_mode"]
            user = row.messages.create(role="user", content=message, input_mode=input_mode)
            assistant = row.messages.create(
                role="assistant", content=reply["answer"], sources=reply["sources"], input_mode=input_mode,
            )
            if reply["analysis"] is not None:
                analysis = save_analysis(user, reply["analysis"])
                reply["analysis"]["scam_type"] = analysis.scam_type.code if analysis.scam_type_id else None
                reply["analysis"]["scam_type_id"] = analysis.scam_type_id
                reply["analysis"]["recommendations"] = recommendation_payload(
                    ordered_recommendations().filter(analysis=analysis),
                )
            row.save(update_fields=["updated_at"])
        return Response({
            "user_message_id": user.pk, "assistant_message_id": assistant.pk,
            **reply, "created_at": localtime(assistant.created_at),
        }, status=201)


class RecommendationClick(APIView):
    def post(self, request, pk, recommendation_id):
        session = owned_session(request, pk)
        rows = AnalysisRecommendation.objects.filter(analysis__message__session=session)
        recommendation = get_object_or_404(rows, pk=recommendation_id)
        rows.filter(pk=recommendation.pk, is_clicked=False).update(is_clicked=True)
        return Response({"id": recommendation.pk, "is_clicked": True})
