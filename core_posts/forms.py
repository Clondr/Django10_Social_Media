from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Comment, Post
from core.utils.validators import FileTypeValidator, MAX_VIDEO_SIZE, ALL_ALLOWED_MIME_TYPES


class NewsForm(forms.Form):
    title = forms.CharField(
        max_length=255,
        label=_('Title'),
        widget=forms.TextInput(attrs={'class': 'post-form-input', 'autocomplete': 'off'}),
    )
    content = forms.CharField(
        label=_('Content'),
        widget=forms.Textarea(attrs={
            'class': 'post-form-input post-form-textarea',
            'rows': 8,
            'placeholder': _('Describe the news...'),
        }),
    )
    file = forms.FileField(
        label=_('Attachment'),
        required=False,
        widget=forms.FileInput(attrs={'class': 'post-form-file'}),
        validators=[FileTypeValidator(allowed_types=ALL_ALLOWED_MIME_TYPES, max_size=MAX_VIDEO_SIZE)],
    )


class PostForm(forms.ModelForm):
    title = forms.CharField(
        max_length=255,
        label=_('Title'),
        help_text=_('Briefly describe what this post is about.'),
        widget=forms.TextInput(attrs={
            'class': 'post-form-input',
            'placeholder': _('For example: My travel notes'),
            'autocomplete': 'off',
        }),
    )
    content = forms.CharField(
        label=_('Post text'),
        help_text=_('Share your thoughts, story, or useful information.'),
        widget=forms.Textarea(attrs={
            'class': 'post-form-input post-form-textarea',
            'placeholder': _('Write something you want to share...'),
            'rows': 8,
        }),
    )
    file = forms.FileField(
        label=_('Attachment'),
        required=False,
        help_text=_('Optional. Images — up to 1 MB, other files — up to 100 MB. Video — up to 10 GB. Supported formats: images, video, audio, documents.'),
        widget=forms.FileInput(attrs={'class': 'post-form-file'}),
        validators=[FileTypeValidator(allowed_types=ALL_ALLOWED_MIME_TYPES, max_size=MAX_VIDEO_SIZE)],
    )

    class Meta:
        model = Post
        fields = ['title', 'content', 'file']


class CommentForm(forms.ModelForm):
    content = forms.CharField(
        label=_('Comment'),
        required=True,
        help_text=_('Share your thoughts or questions.'),
        widget=forms.Textarea(attrs={
            'class': 'comment-form-input comment-form-textarea',
            'placeholder': _('Write a comment...'),
            'rows': 4,
        }),
    )

    class Meta:
        model = Comment
        fields = ['content']