from django.db import models

class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    date = models.DateTimeField()
    end_date = models.DateTimeField(blank=True, null=True)
    location = models.CharField(max_length=200, blank=True, null=True)
    guests = models.ManyToManyField('auth.User', related_name='events', blank=True)
    created_by = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='created_events')
    created_at = models.DateTimeField(auto_now_add=True)
    meet_url = models.URLField(blank=True, null=True)
    whole_day = models.BooleanField(default=False)

    def __str__(self):
        return self.title
