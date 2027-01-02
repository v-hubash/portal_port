from django.contrib import admin

from e_diary.models import Grade, Lesson

# Register your models here.
admin.site.register(Lesson)
admin.site.register(Grade)