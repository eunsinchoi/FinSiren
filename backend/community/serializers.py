from rest_framework import serializers

from finsiren.masking import mask_personal_information
from finsiren.models import Comment, Fraud, Post


class AuthorSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    nickname = serializers.CharField(read_only=True)


class MaskedText(serializers.CharField):
    def to_internal_value(self, data):
        return mask_personal_information(super().to_internal_value(data))


class PostSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(source="user", read_only=True)
    title = MaskedText(max_length=100)
    content = MaskedText()
    scam_type = serializers.SlugRelatedField(
        slug_field="code", queryset=Fraud.objects.all(), allow_null=True, required=False,
    )
    like_count = serializers.IntegerField(read_only=True, default=0)
    comment_count = serializers.IntegerField(read_only=True, default=0)
    liked = serializers.BooleanField(read_only=True, default=False)

    class Meta:
        model = Post
        fields = (
            "id", "author", "category", "scam_type", "title", "content",
            "view_count", "like_count", "comment_count", "liked", "created_at", "updated_at",
        )
        read_only_fields = ("view_count",)

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if validated_data:
            instance.save(update_fields=[*validated_data, "updated_at"])
        return instance


class CommentSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(source="user", read_only=True)
    content = MaskedText()

    class Meta:
        model = Comment
        fields = ("id", "author", "content", "created_at")


class PostFilters(serializers.Serializer):
    category = serializers.ChoiceField(choices=Post.Category.choices, required=False)
    scam_type = serializers.CharField(max_length=30, required=False)
