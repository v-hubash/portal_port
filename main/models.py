from django.db import models
from django.contrib.auth.models import User
from django.views.generic import ListView
from django.contrib.auth.mixins import LoginRequiredMixin

class Topic(models.Model):
    title = models.CharField(max_length=200)
    text = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    likes = models.ManyToManyField(User, related_name='liked_topics', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    image = models.ImageField(upload_to='topics/', blank=True, null=True)
        
    def __str__(self):
        return self.title


class TopicListView(LoginRequiredMixin, ListView):
    model = Topic
    template_name = 'topic_list.html'
    context_object_name = 'topics'

    def get_queryset(self):
        return Topic.objects.filter(author=self.request.user)


class Comment(models.Model):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    image = models.ImageField(upload_to='attachments/', blank=True, null=True)
    likes = models.ManyToManyField(User, related_name='liked_comments', blank=True)


    def __str__(self):
        return self.author.username


