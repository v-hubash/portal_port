from django.urls import path
from . import views
from django.contrib.auth.views import LogoutView

urlpatterns = [
    path('', views.TopicListView.as_view(), name='topic_list'),
    path('topic/create/', views.TopicCreateView.as_view(), name='topic_create'),
    
]