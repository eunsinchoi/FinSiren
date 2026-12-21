from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import UserProfile


class UserSummarySerializer(serializers.ModelSerializer):
    nickname = serializers.CharField(source="profile.nickname", read_only=True, default=None)
    age_group = serializers.CharField(source="profile.age_group", read_only=True, default=None)
    easy_mode = serializers.SerializerMethodField()

    def get_easy_mode(self, user):
        return getattr(getattr(user, "profile", None), "easy_mode", False)

    class Meta:
        model = User
        fields = ("id", "username", "nickname", "age_group", "easy_mode")


class SignupSerializer(UserSummarySerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)
    nickname = serializers.CharField(source="profile.nickname", max_length=30)
    age_group = serializers.ChoiceField(
        source="profile.age_group", choices=UserProfile.AgeGroup.choices, allow_null=True, default=None,
    )

    class Meta(UserSummarySerializer.Meta):
        fields = UserSummarySerializer.Meta.fields + ("password", "password_confirm")

    def validate(self, attrs):
        if attrs.pop("password_confirm") != attrs["password"]:
            raise serializers.ValidationError("비밀번호가 일치하지 않습니다.")
        validate_password(attrs["password"], User(username=attrs["username"]))
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        profile_data = validated_data.pop("profile")
        age_group = profile_data["age_group"]
        user = User.objects.create_user(**validated_data)
        UserProfile.objects.create(
            user=user,
            **profile_data,
            easy_mode=age_group in {
                UserProfile.AgeGroup.SIXTIES,
                UserProfile.AgeGroup.SEVENTIES,
                UserProfile.AgeGroup.EIGHTIES,
                UserProfile.AgeGroup.NINETIES,
                UserProfile.AgeGroup.SIXTY_PLUS,
            },
        )
        return user


class Signup(CreateAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = SignupSerializer


class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        tokens = super().validate(attrs)
        tokens["user"] = UserSummarySerializer(self.user).data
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
