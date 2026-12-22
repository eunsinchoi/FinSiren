from django.contrib import admin

from .models import FAQ, Finance, Fraud, ScamSample


class ScamSampleInline(admin.StackedInline):
    model = ScamSample
    extra = 0


@admin.register(Fraud)
class FraudAdmin(admin.ModelAdmin):
    list_display = ("title", "code", "category", "source")
    list_filter = ("category",)
    search_fields = ("title", "code", "summary")
    inlines = (ScamSampleInline,)


admin.site.register([FAQ, Finance, ScamSample])
