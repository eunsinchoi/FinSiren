from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework.generics import CreateAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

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


class ProfileSerializer(UserSummarySerializer):
    nickname = serializers.CharField(max_length=30, required=False)

    class Meta(UserSummarySerializer.Meta):
        read_only_fields = ("id", "username")

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if validated_data:
            instance.save(update_fields=validated_data.keys())
        return instance


class Me(RetrieveUpdateAPIView):
    http_method_names = ["get", "patch", "head", "options"]
    serializer_class = ProfileSerializer

    def get_object(self):
        return self.request.user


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
