from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import FAQ, Finance, Fraud


class ArticlePages(PageNumberPagination):
    page_size = 10


class Information(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    model = None
    list_fields = ("id", "category", "title", "summary")

    def detail(self, rows, pk):
        return get_object_or_404(rows.values(*self.detail_fields), pk=pk)

    def get(self, request, pk=None):
        rows = self.model.objects.order_by("id")
        if pk is not None:
            return Response(self.detail(rows, pk))
        category = request.query_params.get("category")
        keyword = request.query_params.get("keyword")
        if category:
            rows = rows.filter(category=category)
        if keyword:
            match = Q()
            for field in self.search_fields:
                match |= Q(**{field + "__icontains": keyword})
            rows = rows.filter(match)
        if self.model is FAQ:
            rows = rows.order_by(F("order").asc(nulls_last=True), "id")
            return Response(list(rows.values("id", "category", "question")))
        pages = ArticlePages()
        items = rows.values(*self.list_fields)
        return pages.get_paginated_response(pages.paginate_queryset(items, request))


class FAQView(Information):
    model = FAQ
    search_fields = ("question", "answer")
    detail_fields = ("id", "category", "question", "answer")


class FraudView(Information):
    model = Fraud
    list_fields = Information.list_fields + ("code",)
    search_fields = ("code", "title", "summary", "description", "method", "prevention", "response_guide")
    detail_fields = list_fields + (
        "description", "method", "prevention", "response_guide", "source", "source_url",
    )

    def detail(self, rows, pk):
        fraud = get_object_or_404(rows, pk=pk)
        item = {name: getattr(fraud, name) for name in self.detail_fields}
        item["samples"] = list(fraud.samples.order_by("id").values("id", "sample_text", "source"))
        return item


class FinanceView(Information):
    model = Finance
    search_fields = ("title", "summary", "content")
    detail_fields = ("id", "category", "title", "summary", "content", "source", "source_url")
