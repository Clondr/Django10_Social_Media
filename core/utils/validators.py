"""
File upload validators for security.
"""
import magic
from django.core.exceptions import ValidationError
from django.utils.deconstruct import deconstructible


# Allowed MIME types for different file categories
ALLOWED_IMAGE_MIME_TYPES = {
    'image/png',
    'image/jpeg',
    'image/gif',
    'image/webp',
    'image/bmp',
    'image/svg+xml',
    'image/x-icon',
}

ALLOWED_VIDEO_MIME_TYPES = {
    'video/mp4',
    'video/webm',
    'video/ogg',
    'video/quicktime',
    'video/x-msvideo',
    'video/x-matroska',
}

ALLOWED_AUDIO_MIME_TYPES = {
    'audio/mpeg',
    'audio/wav',
    'audio/ogg',
    'audio/mp4',
    'audio/flac',
    'audio/opus',
}

ALLOWED_DOCUMENT_MIME_TYPES = {
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.ms-excel',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'text/plain',
    'text/csv',
}

ALL_ALLOWED_MIME_TYPES = (
    ALLOWED_IMAGE_MIME_TYPES
    | ALLOWED_VIDEO_MIME_TYPES
    | ALLOWED_AUDIO_MIME_TYPES
    | ALLOWED_DOCUMENT_MIME_TYPES
)

# Maximum file sizes (in bytes)
MAX_IMAGE_SIZE = 1 * 1024 * 1024  # 1 MB
MAX_VIDEO_SIZE = 500 * 1024 * 1024  # 500 MB
MAX_AUDIO_SIZE = 100 * 1024 * 1024  # 100 MB
MAX_DOCUMENT_SIZE = 40 * 1024 * 1024  # 40 MB
MAX_AVATAR_SIZE = MAX_IMAGE_SIZE
MAX_MESSAGE_FILE_SIZE = 100 * 1024 * 1024  # 100 MB


@deconstructible
class FileTypeValidator:
    """
    Validator that checks file MIME type using python-magic.
    """

    def __init__(self, allowed_types=None, max_size=None):
        self.allowed_types = allowed_types or ALL_ALLOWED_MIME_TYPES
        self.max_size = max_size

    def __call__(self, file):
        # Read file header for MIME detection
        file.seek(0)
        header = file.read(2048)
        file.seek(0)

        mime_type = magic.from_buffer(header, mime=True)

        if mime_type not in self.allowed_types:
            raise ValidationError(
                f'File type "{mime_type}" is not allowed. '
                f'Allowed types: {", ".join(sorted(self.allowed_types))}'
            )

        max_size = self.max_size
        if mime_type in ALLOWED_IMAGE_MIME_TYPES:
            max_size = min(max_size, MAX_IMAGE_SIZE) if max_size is not None else MAX_IMAGE_SIZE

        if max_size is not None and file.size > max_size:
            raise ValidationError(
                f'File size exceeds maximum allowed size of {max_size / (1024*1024):.0f} MB.'
            )


@deconstructible
class ImageFileValidator(FileTypeValidator):
    def __init__(self, max_size=MAX_IMAGE_SIZE):
        super().__init__(allowed_types=ALLOWED_IMAGE_MIME_TYPES, max_size=max_size)


@deconstructible
class VideoFileValidator(FileTypeValidator):
    def __init__(self, max_size=MAX_VIDEO_SIZE):
        super().__init__(allowed_types=ALLOWED_VIDEO_MIME_TYPES, max_size=max_size)


@deconstructible
class AudioFileValidator(FileTypeValidator):
    def __init__(self, max_size=MAX_AUDIO_SIZE):
        super().__init__(allowed_types=ALLOWED_AUDIO_MIME_TYPES, max_size=max_size)


@deconstructible
class DocumentFileValidator(FileTypeValidator):
    def __init__(self, max_size=MAX_DOCUMENT_SIZE):
        super().__init__(allowed_types=ALLOWED_DOCUMENT_MIME_TYPES, max_size=max_size)


@deconstructible
class AvatarFileValidator(FileTypeValidator):
    def __init__(self, max_size=MAX_AVATAR_SIZE):
        super().__init__(allowed_types=ALLOWED_IMAGE_MIME_TYPES, max_size=max_size)


@deconstructible
class MessageFileValidator(FileTypeValidator):
    def __init__(self, max_size=MAX_MESSAGE_FILE_SIZE):
        super().__init__(allowed_types=ALL_ALLOWED_MIME_TYPES, max_size=max_size)


def get_file_category(mime_type):
    """Determine file category from MIME type."""
    if mime_type in ALLOWED_IMAGE_MIME_TYPES:
        return 'image'
    if mime_type in ALLOWED_VIDEO_MIME_TYPES:
        return 'video'
    if mime_type in ALLOWED_AUDIO_MIME_TYPES:
        return 'audio'
    if mime_type in ALLOWED_DOCUMENT_MIME_TYPES:
        return 'document'
    return 'unknown'


def validate_file_extension(file, allowed_extensions=None):
    """
    Validate file extension as a secondary check.
    """
    if allowed_extensions is None:
        allowed_extensions = {
            '.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.svg', '.ico',
            '.mp4', '.webm', '.ogg', '.mov', '.avi', '.mkv',
            '.mp3', '.wav', '.m4a', '.flac', '.opus',
            '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.txt', '.csv',
        }

    import os
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in allowed_extensions:
        raise ValidationError(
            f'File extension "{ext}" is not allowed.'
        )


def get_file_kind(file_field):
    """Determine the attachment type based on file extension."""
    if not file_field or not file_field.name:
        return None
    name = file_field.name.lower()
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


class FileCleanupMixin:
    """Mixin to delete old file on save when file field changes."""

    file_field_name = 'file'

    def save(self, *args, **kwargs):
        from django.db import transaction

        # Fetch old file name from DB before save
        old_file_name = None
        if self.pk:
            old_file_name = type(self).objects.filter(pk=self.pk).values_list(self.file_field_name, flat=True).first()

        # Delete old file BEFORE save to avoid race condition where concurrent
        # saves both read the same old file and one's new file gets orphaned
        file_field = getattr(self, self.file_field_name, None)
        new_file_name = file_field.name if file_field else None
        if old_file_name and old_file_name != new_file_name:
            if file_field:
                file_field.storage.delete(old_file_name)

        super().save(*args, **kwargs)