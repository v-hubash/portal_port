from django.urls import path
from . import views

urlpatterns = [
    path('quiz/create', views.QuizCreateView.as_view(), name='quiz_create'),
    path('quiz/list', views.QuizListView.as_view(), name='quiz_list'),
    path('quiz/attempt/<int:attempt_id>/', views.quiz_attempt, name='quiz_attempt'),
    path('quiz/attempt/<int:attempt_id>/result/', views.quiz_result, name='quiz_result'),
    path('quiz/<uuid:uid>/', views.quiz_detail, name='quiz_detail'),
    path('quiz/<uuid:uid>/edit/', views.quiz_edit, name='quiz_edit'),
    path('quiz/<uuid:uid>/review/', views.quiz_review, name='quiz_review'),
    path('quiz/<uuid:uid>/start/', views.quiz_start, name='quiz_start'),
]
