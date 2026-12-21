from django.db.models import Q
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

    def get(self, request, pk=None):
        rows = self.model.objects.order_by("id")
        if pk is not None:
            return Response(get_object_or_404(rows.values(), pk=pk))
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
            return Response(list(rows.values("id", "category", "question")))
        pages = ArticlePages()
        items = rows.values("id", "category", "title", "summary")
        return pages.get_paginated_response(pages.paginate_queryset(items, request))


class FAQView(Information):
    model = FAQ
    search_fields = ("question", "answer")


class FraudView(Information):
    model = Fraud
    search_fields = ("title", "summary", "description", "prevention", "response_guide")


class FinanceView(Information):
    model = Finance
    search_fields = ("title", "summary", "content")
