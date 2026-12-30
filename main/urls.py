from django.urls import path
from . import views

urlpatterns = [
    # Визнач тут свої URL-шляхи
    path('all_grades/', views.all_grades, name='all_grades'),
    path('e-diary/<int:lesson_id>/grades/', views.lesson_grades, name='lesson_grades'),
    path('e-diary/', views.diary_menu, name='diary_menu'),
    path('teacher_diary/', views.teacher_diary, name='teacher_diary'),
    path('lesson_create/', views.lesson_create, name='lesson_create'),
]