from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class AgeGroup(models.TextChoices):
        UNDER_10 = "10대 미만"
        TEENS = "10대"
        TWENTIES = "20대"
        THIRTIES = "30대"
        FORTIES = "40대"
        FIFTIES = "50대"
        SIXTIES = "60대"
        SEVENTIES = "70대"
        EIGHTIES = "80대"
        NINETIES = "90대"
        SIXTY_PLUS = "60대 이상"

    id = models.AutoField(primary_key=True)
    nickname = models.CharField(max_length=30, null=True, blank=True)
    age_group = models.CharField(max_length=10, choices=AgeGroup.choices, null=True, blank=True)
    easy_mode = models.BooleanField(default=False)
    token_version = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "users"


class Session(models.Model):
    class ReplyMode(models.TextChoices):
        CHAT = "CHAT"
        VOICE = "VOICE"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, db_column="user_id", on_delete=models.CASCADE)
    title = models.CharField(max_length=100, default="새로운 대화")
    reply_mode = models.CharField(max_length=10, choices=ReplyMode.choices, default=ReplyMode.CHAT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "conversations"


class Message(models.Model):
    class InputMode(models.TextChoices):
        TEXT = "TEXT"
        VOICE = "VOICE"

    session = models.ForeignKey(
        Session, db_column="conversation_id", related_name="messages", on_delete=models.CASCADE,
    )
    role = models.CharField(max_length=10, choices=[("user", "User"), ("assistant", "Assistant")])
    content = models.TextField()
    input_mode = models.CharField(max_length=10, choices=InputMode.choices, default=InputMode.TEXT)
    sources = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "messages"


class FAQ(models.Model):
    category = models.CharField(max_length=20, blank=True)
    question = models.CharField(max_length=200)
    answer = models.TextField()
    order = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "faqs"


class Article(models.Model):
    category = models.CharField(max_length=80)
    title = models.CharField(max_length=250)
    summary = models.TextField()
    source = models.CharField(max_length=150)
    source_url = models.URLField()

    class Meta:
        abstract = True


class Fraud(Article):
    code = models.CharField(max_length=30, unique=True)
    title = models.CharField(max_length=50, db_column="name")
    description = models.TextField()
    method = models.TextField(blank=True)
    prevention = models.TextField(db_column="prevention_tip")
    keywords = models.JSONField(default=list, blank=True)
    response_guide = models.TextField()

    class Meta:
        db_table = "scam_types"

    def __str__(self):
        return self.title


class ScamSample(models.Model):
    scam_type = models.ForeignKey(Fraud, related_name="samples", on_delete=models.CASCADE)
    sample_text = models.TextField()
    source = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = "scam_samples"


class SmishingSample(models.Model):
    content = models.TextField()
    is_smishing = models.BooleanField()

    class Meta:
        db_table = "smishing_samples"


class Analysis(models.Model):
    message = models.OneToOneField(Message, related_name="result", on_delete=models.CASCADE)
    scam_type = models.ForeignKey(Fraud, null=True, blank=True, on_delete=models.SET_NULL)
    risk_level = models.CharField(max_length=10)
    risk_score = models.IntegerField(null=True, blank=True)
    summary = models.TextField(blank=True)
    requested_action = models.TextField(blank=True)
    glossary = models.JSONField(default=list, blank=True)
    analysis_source = models.CharField(max_length=12, blank=True)
    red_flags = models.JSONField(default=list, blank=True)
    action_guide = models.JSONField(default=list, blank=True)
    prediction = models.CharField(max_length=30, default="unknown")
    confidence = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "analyses"


class DetectedURL(models.Model):
    analysis = models.ForeignKey(Analysis, related_name="detected_urls", on_delete=models.CASCADE)
    url = models.URLField(max_length=500)
    is_shortened = models.BooleanField(null=True, blank=True)
    threat_type = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=20, default="unknown")

    class Meta:
        db_table = "detected_urls"


class AnalysisRecommendation(models.Model):
    analysis = models.ForeignKey(Analysis, related_name="recommendations", on_delete=models.CASCADE)
    scam_type = models.ForeignKey(Fraud, on_delete=models.CASCADE)
    score = models.FloatField(null=True, blank=True)
    is_clicked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "analysis_recommendations"
        constraints = [models.UniqueConstraint(
            fields=["analysis", "scam_type"], name="unique_recommended_scam_type",
        )]


class Post(models.Model):
    class Category(models.TextChoices):
        HELP = "HELP"
        ALERT = "ALERT"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    scam_type = models.ForeignKey(Fraud, null=True, blank=True, on_delete=models.SET_NULL)
    category = models.CharField(max_length=10, choices=Category.choices)
    title = models.CharField(max_length=100)
    content = models.TextField()
    view_count = models.PositiveBigIntegerField(default=0)
    is_edited = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "posts"


class Comment(models.Model):
    post = models.ForeignKey(Post, related_name="comments", on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField()
    is_edited = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "comments"


class PostLike(models.Model):
    post = models.ForeignKey(Post, related_name="likes", on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    class Meta:
        db_table = "post_likes"
        constraints = [models.UniqueConstraint(fields=["post", "user"], name="unique_post_like")]


class Finance(Article):
    content = models.TextField()
