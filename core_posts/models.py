from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from core.utils.validators import FileTypeValidator, ALL_ALLOWED_MIME_TYPES, MAX_VIDEO_SIZE

# Create your models here.
class Comment(models.Model):
    author = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.content[:25]  # Return the first 25 characters of the comment

class Post(models.Model):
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
    comments = models.ManyToManyField(Comment, related_name='post_comments', blank=True)
    reactions = GenericRelation('Reaction', related_query_name='post')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_file_name = self.file.name if self.file else None

    def __str__(self):
        return self.title

    @property
    def file_kind(self):
        """Determine the attachment type based on file extension."""
        if not self.file:
            return None
        name = self.file.name.lower()
        image_exts = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.svg', '.ico')
        video_exts = ('.mp4', '.webm', '.ogg', '.mov', '.avi', '.mkv')
        audio_exts = ('.mp3', '.wav', '.ogg', '.m4a', '.flac', '.opus')
        if name.endswith(image_exts):
            return 'image'
        if name.endswith(video_exts):
            return 'video'
        if name.endswith(audio_exts):
            return 'audio'
        return 'document'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self._original_file_name and self._original_file_name != self.file.name:
            self.file.storage.delete(self._original_file_name)
        # Update the stored original file name for subsequent saves
        self._original_file_name = self.file.name if self.file else None

    def has_user_commented(self, user):
        """
        Check if the user has already commented on this post.
        Returns True if the user has commented, False otherwise.
        """
        return self.comments.filter(author=user).exists()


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

class News(models.Model):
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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_file_name = self.file.name if self.file else None

    def __str__(self):
        return self.title

    @property
    def file_kind(self):
        """Determine the attachment type based on file extension."""
        if not self.file:
            return None
        name = self.file.name.lower()
        image_exts = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.svg', '.ico')
        video_exts = ('.mp4', '.webm', '.ogg', '.mov', '.avi', '.mkv')
        audio_exts = ('.mp3', '.wav', '.ogg', '.m4a', '.flac', '.opus')
        if name.endswith(image_exts):
            return 'image'
        if name.endswith(video_exts):
            return 'video'
        if name.endswith(audio_exts):
            return 'audio'
        return 'document'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self._original_file_name and self._original_file_name != self.file.name:
            self.file.storage.delete(self._original_file_name)
        # Update the stored original file name for subsequent saves
        self._original_file_name = self.file.name if self.file else None


@receiver(post_delete, sender=Post)
@receiver(post_delete, sender=News)
def auto_delete_file_on_delete(sender, instance, **kwargs):
    """Удаляет прикрепленный файл при удалении объекта Post или News."""
    file_field = getattr(instance, 'file', None)
    if file_field and file_field.name:
        file_field.delete(save=False)