from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from core.utils.validators import FileTypeValidator, ALL_ALLOWED_MIME_TYPES, MAX_VIDEO_SIZE, get_file_kind, FileCleanupMixin

# Create your models here.
class Comment(models.Model):
    author = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    post = models.ForeignKey('Post', on_delete=models.CASCADE, related_name='comments')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Prevent duplicate comments by same user on same post
        unique_together = ('author', 'post')

    def __str__(self):
        return self.content[:25]

class Post(FileCleanupMixin, models.Model):
    author = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    content = models.TextField()
    file = models.FileField(
        upload_to='post_files/',
        blank=True,
        null=True,
        validators=[FileTypeValidator(allowed_types=ALL_ALLOWED_MIME_TYPES, max_size=MAX_VIDEO_SIZE)],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reactions = GenericRelation('Reaction', related_query_name='post')

    def __str__(self):
        return self.title

    @property
    def file_kind(self):
        return get_file_kind(self.file)


class Reaction(models.Model):
    REACTION_CHOICES = [
        ('like', 'Like'),
        ('dislike', 'Dislike'),
    ]
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey('content_type', 'object_id')
    reaction_type = models.CharField(max_length=10, choices=REACTION_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'content_type', 'object_id')  # Ensure a user can react only once per object

    def __str__(self):
        return f"{self.user.username} reacted with {self.reaction_type} to {self.content_object}"

class Subscription(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='subscribers')
    follower = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='following')
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together = ('user', 'follower')  # Ensure a follower can subscripbe only once per user

    def __str__(self):
        return f"{self.follower.username} is following {self.user.username}"

class News(FileCleanupMixin, models.Model):
    author = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True)
    title = models.CharField(max_length=255)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    file = models.FileField(
        upload_to='news_files/',
        blank=True,
        null=True,
        validators=[FileTypeValidator(allowed_types=ALL_ALLOWED_MIME_TYPES, max_size=MAX_VIDEO_SIZE)],
    )
    reactions = GenericRelation('Reaction', related_query_name='news')

    file_field_name = 'file'

    def __str__(self):
        return self.title

    @property
    def file_kind(self):
        return get_file_kind(self.file)


@receiver(post_delete, sender=Post)
@receiver(post_delete, sender=News)
def auto_delete_file_on_delete(sender, instance, **kwargs):
    """Удаляет прикрепленный файл при удалении объекта Post или News."""
    file_field = getattr(instance, 'file', None)
    if file_field and file_field.name:
        file_field.delete(save=False)