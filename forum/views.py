from django.shortcuts import render
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.contrib.auth.forms import UserCreationForm
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView
from .models import Topic, Comment
from .forms import TopicForm, CommentForm
from accounts.mixins import ModeratorRequiredMixin, AdminsRequiredMixin

# Create your views here.

class TopicCreateView(ModeratorRequiredMixin, CreateView):
    model = Topic
    template_name = 'forum/topic_create.html'
    form_class = TopicForm
    success_url = reverse_lazy('topic_list') 

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

class TopicListView(LoginRequiredMixin, ListView):
    model = Topic
    template_name = 'forum/topic_list.html'
    context_object_name = 'topics'

    def get_queryset(self):
        return Topic.objects.all()
        