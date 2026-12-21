from django.contrib import admin
from .models import FAQ, Finance, Fraud

admin.site.register([FAQ, Finance, Fraud])
