from django.contrib import admin
from .models import FAQ, Finance, Fraud, ScamSample

admin.site.register([FAQ, Finance, Fraud, ScamSample])
