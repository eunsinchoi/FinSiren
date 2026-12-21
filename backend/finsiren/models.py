from django.conf import settings
from django.db import models


class Session(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=200, default="새로운 대화")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Message(models.Model):
    session = models.ForeignKey(Session, related_name="messages", on_delete=models.CASCADE)
    role = models.CharField(max_length=10)
    content = models.TextField()
    analysis = models.JSONField(null=True)
    sources = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)


class FAQ(models.Model):
    category = models.CharField(max_length=80)
    question = models.TextField()
    answer = models.TextField()


class Article(models.Model):
    category = models.CharField(max_length=80)
    title = models.CharField(max_length=250)
    summary = models.TextField()
    source = models.CharField(max_length=150)
    source_url = models.URLField()

    class Meta:
        abstract = True


class Fraud(Article):
    description = models.TextField()
    prevention = models.TextField()
    response_guide = models.TextField()


class Finance(Article):
    content = models.TextField()
