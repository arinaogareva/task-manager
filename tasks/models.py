from django.db import models
from django.contrib.auth.models import User


class Task(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    due_at = models.DateTimeField()
    done = models.BooleanField(default=False)

    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='owned_tasks'
    )

    shared_with = models.ManyToManyField(
        User,
        related_name='shared_tasks',
        blank=True
    )

    def __str__(self):
        return f"{self.title} (owner={self.owner.username})"
