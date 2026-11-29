from django import forms
from .models import Comment, Post
from core.utils.validators import FileTypeValidator, MAX_VIDEO_SIZE, ALL_ALLOWED_MIME_TYPES


class NewsForm(forms.Form):
    title = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'post-form-input', 'autocomplete': 'off'}),
    )
    content = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'post-form-input post-form-textarea',
            'rows': 8,
        }),
    )
    file = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={'class': 'post-form-file'}),
        validators=[FileTypeValidator(allowed_types=ALL_ALLOWED_MIME_TYPES, max_size=MAX_VIDEO_SIZE)],
    )


class PostForm(forms.ModelForm):
    title = forms.CharField(
        max_length=200,
        label='Заголовок',
        help_text='Коротко опишіть, про що цей пост.',
        widget=forms.TextInput(attrs={
            'class': 'post-form-input',
            'placeholder': 'Наприклад: Мої нотатки про подорож',
            'autocomplete': 'off',
        }),
    )
    content = forms.CharField(
        label='Текст посту',
        help_text='Поділіться думками, історією або корисною інформацією.',
        widget=forms.Textarea(attrs={
            'class': 'post-form-input post-form-textarea',
            'placeholder': 'Напишіть щось, чим хочеться поділитися...',
            'rows': 8,
        }),
    )
    file = forms.FileField(
        label='Вкладення',
        required=False,
        help_text='Необов’язково. Зображення — до 1 МБ, інші файли — до 100 МБ. Відео — до 10 ГБ. Підтримувані формати: зображення, відео, аудіо, документи.',
        widget=forms.FileInput(attrs={'class': 'post-form-file'}),
        validators=[FileTypeValidator(allowed_types=ALL_ALLOWED_MIME_TYPES, max_size=MAX_VIDEO_SIZE)],
    )

    class Meta:
        model = Post
        fields = ['title', 'content', 'file']

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            # Additional validation can be added here
            pass
        return file

class CommentForm(forms.ModelForm):
    content = forms.CharField(
        label='Коментар',
        required=True,
        help_text='Поділіться своїми думками або запитаннями.',
        widget=forms.Textarea(attrs={
            'class': 'comment-form-input comment-form-textarea',
            'placeholder': 'Напишіть коментар...',
            'rows': 4,
        }),
    )

    class Meta:
        model = Comment
        fields = ['content']