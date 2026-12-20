from django.contrib import admin

from main.models import Grade, Lesson

# Register your models here.
admin.site.register(Lesson)
admin.site.register(Grade)