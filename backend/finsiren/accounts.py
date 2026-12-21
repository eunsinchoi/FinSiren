from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView


class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ("id", "username", "password", "password_confirm", "email")
        extra_kwargs = {"email": {"required": True, "allow_blank": False}}

    def validate(self, attrs):
        if attrs.pop("password_confirm") != attrs["password"]:
            raise serializers.ValidationError("비밀번호가 일치하지 않습니다.")
        validate_password(attrs["password"], User(username=attrs["username"], email=attrs["email"]))
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class Signup(CreateAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = SignupSerializer


class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        tokens = super().validate(attrs)
        tokens["user"] = {"id": self.user.pk, "username": self.user.username}
        return tokens


class Login(TokenObtainPairView):
    serializer_class = LoginSerializer


class Logout(APIView):
    def post(self, request):
        if not isinstance(request.data, dict) or not isinstance(request.data.get("refresh"), str) or not request.data["refresh"]:
            raise serializers.ValidationError("refresh 토큰이 필요합니다.")
        try:
            token = RefreshToken(request.data["refresh"])
            if str(token.get("user_id")) != str(request.user.pk):
                raise InvalidToken()
            token.blacklist()
        except TokenError as exc:
            raise InvalidToken() from exc
        return Response({"message": "로그아웃되었습니다."})
