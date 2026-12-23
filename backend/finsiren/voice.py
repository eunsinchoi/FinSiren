from django.http import HttpResponse
from rest_framework import serializers
from rest_framework.renderers import JSONRenderer
from rest_framework.views import APIView

from ai import speech


class Reading(serializers.Serializer):
    language = serializers.CharField(default="ko", max_length=20)
    text = serializers.CharField()
    speed = serializers.FloatField(default=1.15, min_value=0.25, max_value=4.0)


class AudioRenderer(JSONRenderer):
    media_type = "audio/mpeg"
    format = "mp3"


class TTS(APIView):
    renderer_classes = [JSONRenderer, AudioRenderer]

    def post(self, request):
        data = Reading(data=request.data)
        data.is_valid(raise_exception=True)
        return HttpResponse(speech.synthesize(**data.validated_data), content_type="audio/mpeg")
