from django.http import HttpResponse
from rest_framework import serializers
from rest_framework.parsers import MultiPartParser
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from .client import call_ai
from .errors import ServiceError


class SpeechInput(serializers.Serializer):
    language = serializers.CharField(default="ko", max_length=20)


class Recording(SpeechInput):
    audio = serializers.FileField()


class Reading(SpeechInput):
    text = serializers.CharField()
    speed = serializers.FloatField(default=1.15, min_value=0.25, max_value=4.0)


class STT(APIView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        data = Recording(data=request.data)
        data.is_valid(raise_exception=True)
        audio = data.validated_data["audio"]
        if audio.size > 25 * 1024**2:
            raise ServiceError(413, "AUDIO_TOO_LARGE", "음성 파일은 25MB까지 가능합니다.")
        return Response(call_ai("speech/stt", data={"language": data.validated_data["language"]},
                                files={"audio": (audio.name, audio, audio.content_type)}))


class AudioRenderer(JSONRenderer):
    media_type = "audio/mpeg"
    format = "mp3"


class TTS(APIView):
    renderer_classes = [JSONRenderer, AudioRenderer]

    def post(self, request):
        data = Reading(data=request.data)
        data.is_valid(raise_exception=True)
        return HttpResponse(call_ai("speech/tts", json=data.validated_data), content_type="audio/mpeg")
