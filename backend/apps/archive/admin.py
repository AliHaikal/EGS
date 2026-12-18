from django.contrib import admin

from .models import Award, PastEvent, Placing

admin.site.register([PastEvent, Placing, Award])
