from copy import copy

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import UserRateThrottle
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.settings import api_settings

from finsiren.errors import ServiceError

from .verification import VERIFICATION_MAX_AGE, issue_password_verification, require_password_verification

User = get_user_model()


class UserSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "nickname", "age_group", "easy_mode")
        read_only_fields = fields


class SignupSerializer(UserSummarySerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)
    nickname = serializers.CharField(max_length=30)
    age_group = serializers.ChoiceField(
        choices=User.AgeGroup.choices, allow_null=True, default=None,
    )

    class Meta(UserSummarySerializer.Meta):
        fields = UserSummarySerializer.Meta.fields + ("password", "password_confirm")
        read_only_fields = ("id", "easy_mode")

    def validate(self, attrs):
        if attrs.pop("password_confirm") != attrs["password"]:
            raise serializers.ValidationError("비밀번호가 일치하지 않습니다.")
        validate_password(attrs["password"], User(username=attrs["username"]))
        return attrs

    def create(self, validated_data):
        validated_data["easy_mode"] = validated_data["age_group"] in {
            User.AgeGroup.SIXTIES,
            User.AgeGroup.SEVENTIES,
            User.AgeGroup.EIGHTIES,
            User.AgeGroup.NINETIES,
            User.AgeGroup.SIXTY_PLUS,
        }
        return User.objects.create_user(**validated_data)


class Signup(CreateAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = SignupSerializer


class LoginSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["token_version"] = user.token_version
        return token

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


class AccountRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        token = self.token_class(attrs["refresh"])
        with transaction.atomic():
            user = User.objects.select_for_update().filter(
                pk=token.get(api_settings.USER_ID_CLAIM),
            ).first()
            if user is None or not user.is_active or token.get("token_version", 0) != user.token_version:
                raise InvalidToken("로그인 정보가 유효하지 않습니다. 다시 로그인해 주세요.")
            return super().validate(attrs)


class Refresh(TokenRefreshView):
    serializer_class = AccountRefreshSerializer


class PasswordVerificationThrottle(UserRateThrottle):
    scope = "password_verification"
    rate = "5/min"


class PasswordInput(serializers.Serializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class VerifyPassword(APIView):
    throttle_classes = [PasswordVerificationThrottle]

    def post(self, request):
        data = PasswordInput(data=request.data)
        data.is_valid(raise_exception=True)
        with transaction.atomic():
            user = get_object_or_404(User.objects.select_for_update(), pk=request.user.pk)
            if not user.check_password(data.validated_data["password"]):
                raise ServiceError(400, "INVALID_PASSWORD", "비밀번호가 올바르지 않습니다.")
            token = issue_password_verification(user)
        return Response({"verification_token": token, "expires_in": VERIFICATION_MAX_AGE})


class AccountUpdateSerializer(serializers.ModelSerializer):
    nickname = serializers.CharField(max_length=30, required=False)
    age_group = serializers.ChoiceField(choices=User.AgeGroup.choices, allow_null=True, required=False)
    new_password = serializers.CharField(write_only=True, required=False, trim_whitespace=False)
    new_password_confirm = serializers.CharField(write_only=True, required=False, trim_whitespace=False)

    class Meta:
        model = User
        fields = UserSummarySerializer.Meta.fields + ("new_password", "new_password_confirm")
        read_only_fields = ("id",)

    def validate(self, attrs):
        password = attrs.get("new_password")
        confirmation = attrs.pop("new_password_confirm", None)
        if password is None and confirmation is not None:
            raise serializers.ValidationError({"new_password": "새 비밀번호를 입력해 주세요."})
        if password is not None:
            if password != confirmation:
                raise serializers.ValidationError({"new_password_confirm": "비밀번호가 일치하지 않습니다."})
            candidate = copy(self.instance)
            candidate.username = attrs.get("username", candidate.username)
            validate_password(password, candidate)
        return attrs

    def update(self, instance, validated_data):
        password = validated_data.pop("new_password", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        fields = list(validated_data)
        if password is not None:
            instance.set_password(password)
            instance.token_version += 1
            fields.extend(["password", "token_version"])
        if fields:
            instance.save(update_fields=fields)
        return instance


class WithdrawalInput(serializers.Serializer):
    confirm = serializers.BooleanField()

    def validate_confirm(self, value):
        if not value:
            raise serializers.ValidationError("탈퇴 확인이 필요합니다.")
        return value


class Me(APIView):
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get(self, request):
        return Response(UserSummarySerializer(request.user).data)

    def patch(self, request):
        try:
            with transaction.atomic():
                user = get_object_or_404(User.objects.select_for_update(), pk=request.user.pk)
                if isinstance(request.data, dict) and set(request.data) - {"easy_mode"}:
                    require_password_verification(request, user)
                data = AccountUpdateSerializer(user, data=request.data, partial=True)
                data.is_valid(raise_exception=True)
                password_changed = "new_password" in data.validated_data
                user = data.save()
        except IntegrityError as exc:
            raise serializers.ValidationError({"username": "이미 사용 중인 아이디입니다."}) from exc
        return Response({
            **UserSummarySerializer(user).data,
            "reauthentication_required": password_changed,
        })

    def delete(self, request):
        with transaction.atomic():
            user = get_object_or_404(User.objects.select_for_update(), pk=request.user.pk)
            require_password_verification(request, user)
            data = WithdrawalInput(data=request.data)
            data.is_valid(raise_exception=True)
            user.delete()
        return Response(status=204)
