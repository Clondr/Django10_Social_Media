from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Prefetch, Count
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils.translation import gettext as _
from django.db import IntegrityError, transaction
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from .models import Post, Comment, Reaction, Subscription, News
from .forms import NewsForm, PostForm, CommentForm
from django.contrib.auth.models import User
from core_profile.models import Profile
from core_profile.notifications import create_notice, notifications_enabled
# Create your views here.


def post_list(request):
    search_query = request.GET.get('q', '').strip()
    if search_query:
        posts = Post.objects.filter(
            Q(title__icontains=search_query)
            | Q(content__icontains=search_query)
            | Q(author__username__icontains=search_query)
        ).distinct().select_related('author', 'author__profile').order_by('-created_at')
    else:
        posts = Post.objects.all().select_related('author', 'author__profile').order_by('-created_at')
    return render(request, 'core_posts/post_list.html', {
        'posts': posts,
        'search_query': search_query,
    })


def post_detail(request, post_id):
    # Logic to retrieve and display a specific post by its ID
    post = get_object_or_404(Post.objects.select_related('author', 'author__profile').prefetch_related(
        Prefetch('comments', queryset=Comment.objects.select_related('author', 'author__profile'))
    ).annotate(
        like_count=Count('reactions', filter=Q(reactions__reaction_type='like')),
        dislike_count=Count('reactions', filter=Q(reactions__reaction_type='dislike'))
    ), id=post_id)
    user_reaction = None
    user_has_commented = False
    if request.user.is_authenticated:
        user_reaction = post.reactions.filter(
            user=request.user
        ).values_list('reaction_type', flat=True).first()
        # Use prefetched comments to avoid extra query
        user_has_commented = any(c.author_id == request.user.id for c in post.comments.all())
    return render(request, 'core_posts/post_detail.html', {
        'post': post,
        'file_kind': post.file_kind,
        'reaction_counts': {
            'like': post.like_count,
            'dislike': post.dislike_count,
        },
        'user_reaction': user_reaction,
        'user_has_commented': user_has_commented,
    })


@login_required
def create_post(request):
    if request.method == 'POST':
        # Logic to handle post creation
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            return redirect('post_detail', post_id=post.id)
    else:
        form = PostForm()
    return render(request, 'core_posts/create_post.html', {'form': form})


@login_required
def delete_post(request, post_id):
    # Logic to delete a specific post by its ID
    post = get_object_or_404(Post.objects.select_related('author', 'author__profile'), id=post_id)
    is_admin = hasattr(request.user, 'profile') and request.user.profile.role == 'admin'
    is_author = request.user == post.author

    if not (is_admin or is_author):
        return redirect('home')

    if request.method == 'POST':
        post.delete()
        if is_admin and notifications_enabled(post.author.profile, 'receive_administration_notifications'):
            create_notice(
                post.author.profile,
                _('Your post "{title}" was deleted by an administrator.').format(title=post.title),
                'administration',
            )
        return redirect('post_list')

    return render(request, 'core_posts/confirm_delete.html', {'post': post})


@login_required
@require_POST
def delete_post_attachment(request, post_id):
    post = get_object_or_404(Post.objects.select_related('author', 'author__profile'), id=post_id)
    is_admin = hasattr(request.user, 'profile') and request.user.profile.role == 'admin'

    if request.user != post.author and not request.user.is_superuser and not is_admin:
        return redirect('home')

    if post.file:
        post.file = None
        if is_admin and notifications_enabled(post.author.profile, 'receive_administration_notifications'):
            create_notice(
                post.author.profile,
                _('An administrator deleted an attachment from your post "{title}".').format(title=post.title),
                'administration',
            )
        post.save()
    return redirect('post_detail', post_id=post.id)


@login_required
@require_POST
def delete_news_attachment(request, news_id):
    news = get_object_or_404(News.objects.select_related('author', 'author__profile'), id=news_id)
    is_admin = hasattr(request.user, 'profile') and request.user.profile.role == 'admin'

    if request.user != news.author and not request.user.is_superuser and not is_admin:
        return redirect('home')

    if news.file:
        news.file = None
        news.save()
    return redirect('news_detail', news_id=news.id)


@login_required
def edit_post(request, post_id):
    # Logic to edit a specific post by its ID
    post = get_object_or_404(Post, id=post_id)
    if request.user.profile.role == 'admin' or request.user == post.author:
        if request.method == 'POST':
            form = PostForm(request.POST, request.FILES, instance=post)
            if form.is_valid():
                form.save()
                return redirect('post_detail', post_id=post.id)
        else:
            form = PostForm(instance=post)
        return render(request, 'core_posts/edit_post.html', {'form': form, 'post': post})


@login_required
def create_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.author = request.user
            comment.post = post
            try:
                with transaction.atomic():
                    comment.save()
            except IntegrityError:
                # Duplicate comment - redirect to post detail instead of showing error
                return redirect('post_detail', post_id=post.id)
            return redirect('post_detail', post_id=post.id)
    else:
        form = CommentForm()

    return render(request, 'core_posts/create_comment.html', {'post': post, 'form': form})


@login_required
def delete_comment(request, post_id, comment_id):
    post = get_object_or_404(Post.objects.select_related('author', 'author__profile'), id=post_id)
    comment = get_object_or_404(Comment.objects.select_related('author', 'author__profile'), id=comment_id, post=post)

    is_admin = hasattr(request.user, 'profile') and request.user.profile.role == 'admin'
    is_author = request.user == comment.author

    if not (is_admin or is_author):
        return redirect('home')

    if request.method == 'POST':
        comment.delete()
        if is_admin and notifications_enabled(comment.author.profile, 'receive_administration_notifications'):
            create_notice(
                comment.author.profile,
                _('Your comment on post "{title}" was deleted by an administrator.').format(title=post.title),
                'administration',
            )
        return redirect('post_detail', post_id=post.id)

    return render(request, 'core_posts/confirm_delete_comment.html', {'post': post, 'comment': comment})


@login_required
def edit_comment(request, comment_id):
    comment = get_object_or_404(Comment.objects.select_related('author', 'author__profile', 'post'), id=comment_id)
    post = comment.post

    is_admin = hasattr(request.user, 'profile') and request.user.profile.role == 'admin'

    if request.user != comment.author and not is_admin:
        return redirect('home')

    if request.method == 'POST':
        form = CommentForm(request.POST, instance=comment)
        if form.is_valid():
            form.save()
            return redirect('post_detail', post_id=post.id)
    else:
        form = CommentForm(instance=comment)
    return render(request, 'core_posts/edit_comment.html', {'post': post, 'comment': comment, 'form': form})


@login_required
@require_POST
def react_to_post(request, content_type, post_id, reaction_type):
    """
    Handle reactions for both Post and News models.
    """
    if content_type == 'news':
        obj = get_object_or_404(News, id=post_id)
        redirect_url = 'news_detail'
        redirect_kwarg = 'news_id'
        ws_group_prefix = 'news_reactions'
    else:  # default to post
        obj = get_object_or_404(Post, id=post_id)
        redirect_url = 'post_detail'
        redirect_kwarg = 'post_id'
        ws_group_prefix = 'post_reactions'

    if request.method == 'POST':
        valid_reactions = dict(Reaction.REACTION_CHOICES)
        if reaction_type not in valid_reactions:
            return JsonResponse({'error': _('Invalid reaction type.')}, status=400)

        # Both Post and News have reactions GenericRelation
        if hasattr(obj, 'reactions'):
            # Check if the user has already reacted to this object
            existing_reaction = obj.reactions.filter(user=request.user).first()
            current_reaction = reaction_type
            if existing_reaction:
                # If the reaction type is the same, remove the reaction (toggle off)
                if existing_reaction.reaction_type == reaction_type:
                    existing_reaction.delete()
                    current_reaction = None
                else:
                    # Update the reaction type
                    existing_reaction.reaction_type = reaction_type
                    existing_reaction.save()
            else:
                # Create a new reaction
                obj.reactions.create(user=request.user, reaction_type=reaction_type)
            # Aggregation for likes and dislikes
            reaction_counts = obj.reactions.aggregate(
                like_count=Count('id', filter=Q(reaction_type='like')),
                dislike_count=Count('id', filter=Q(reaction_type='dislike'))
            )
            reaction = {
                'post_id': obj.id,
                'likes': reaction_counts['like_count'],
                'dislikes': reaction_counts['dislike_count'],
                'user_id': request.user.id,
                'reaction_type': current_reaction,
                'content_type': content_type,
            }
        else:
            # Fallback for objects without reactions
            reaction = {
                'post_id': obj.id,
                'likes': 0,
                'dislikes': 0,
                'user_id': request.user.id,
                'reaction_type': reaction_type,
                'content_type': content_type,
            }

        # Send WebSocket update to the appropriate group
        if hasattr(obj, 'reactions'):
            channel_layer = get_channel_layer()
            async_to_sync(channel_layer.group_send)(
                f'{ws_group_prefix}_{obj.id}',
                {'type': 'reaction.update', 'reaction': reaction},
            )

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse(reaction)
        # Redirect appropriately based on object type
        return redirect(redirect_url, **{redirect_kwarg: obj.id})
    return JsonResponse({'error': _('POST required.')}, status=405)


@login_required
def subscribe_to_user(request, user_id):
    if request.method == 'POST':
        user_to_follow = get_object_or_404(User, id=user_id)
        if user_to_follow == request.user:
            return JsonResponse({'error': _('You cannot follow yourself.')}, status=400)
        subscription, created = Subscription.objects.get_or_create(user=user_to_follow, follower=request.user)
        if not created:
            return JsonResponse({'error': _('You are already following this user.')}, status=400)
        if notifications_enabled(user_to_follow.profile, 'receive_subscription_notifications'):
            create_notice(
                user_to_follow.profile,
                _('{username} subscribed to you.').format(username=request.user.username),
                'subscription',
            )
        return JsonResponse({'message': _('You are now following {username}.').format(username=user_to_follow.username)})
    return JsonResponse({'error': _('POST required.')}, status=405)


@login_required
def all_subscriptions(request):
    subscriptions = Subscription.objects.filter(follower=request.user)
    return render(request, 'core_posts/all_subscriptions.html', {'subscriptions': subscriptions})


@login_required
def unsubscribe_from_user(request, user_id):
    if request.method == 'POST':
        user_to_unfollow = get_object_or_404(User, id=user_id)
        subscription = Subscription.objects.filter(user=user_to_unfollow, follower=request.user).first()
        if subscription:
            subscription.delete()
            return JsonResponse({'message': _('You have unsubscribed from {username}.').format(username=user_to_unfollow.username)})
        else:
            return JsonResponse({'error': _('You are not following this user.')}, status=400)
    return JsonResponse({'error': _('POST required.')}, status=405)


@login_required
def recommendation_for_user(request):
    # Get the current user's profile safely
    user_profile = getattr(request.user, 'profile', None)
    if not user_profile:
        return render(request, 'core_posts/ribbon.html', {'recommended_posts': Post.objects.none()})

    # Get friend user IDs directly to avoid complex joins through Profile
    friend_user_ids = list(user_profile.friends.values_list('user_id', flat=True)) if hasattr(user_profile, 'friends') else []

    # Get the users the current user is subscribed to
    subscriptions = list(Subscription.objects.filter(follower=request.user).values_list('user', flat=True))

    # Get posts from friends/subscribed authors that the user hasn't commented on yet
    commented_post_ids = list(Comment.objects.filter(author=request.user).values_list('post_id', flat=True))
    recommended_posts = Post.objects.filter(
        Q(author_id__in=friend_user_ids) |
        Q(author_id__in=subscriptions)
    ).exclude(
        id__in=commented_post_ids
    ).order_by('-created_at')

    return render(request, 'core_posts/ribbon.html', {
        'recommended_posts': recommended_posts,
    })


@login_required
def create_news(request):
    if not (hasattr(request.user, 'profile') and request.user.profile.role == 'admin'):
        return redirect('home')  # Redirect non-admin users to home or another page
    form = NewsForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        news = News(
            title=form.cleaned_data['title'],
            content=form.cleaned_data['content'],
            file=form.cleaned_data['file'],
            author=request.user,
        )
        news.save()
        return redirect('news_detail', news_id=news.id)
    return render(request, 'news/create_news.html', {'form': form})


@login_required
def edit_news(request, news_id):
    if not (hasattr(request.user, 'profile') and request.user.profile.role == 'admin'):
        return redirect('home')  # Redirect non-admin users to home or another page
    news = get_object_or_404(News, id=news_id)
    form = NewsForm(
        request.POST or None,
        request.FILES or None,
        initial={'title': news.title, 'content': news.content},
    )
    if request.method == 'POST' and form.is_valid():
        news.title = form.cleaned_data['title']
        news.content = form.cleaned_data['content']
        if form.cleaned_data['file']:
            news.file = form.cleaned_data['file']
        news.save()
        return redirect('news_detail', news_id=news.id)
    return render(request, 'news/edit_news.html', {'news': news, 'form': form})


@login_required
def delete_news(request, news_id):
    if not (hasattr(request.user, 'profile') and request.user.profile.role == 'admin'):
        return redirect('home')  # Redirect non-admin users to home or another page
    news = get_object_or_404(News, id=news_id)
    if request.method == 'POST':
        news.delete()
        return redirect('news_list')
    return render(request, 'news/confirm_delete_news.html', {'news': news})


def news_list(request):
    search_query = request.GET.get('q', '').strip()
    if search_query:
            news_items = News.objects.filter(
                Q(title__icontains=search_query)
                | Q(content__icontains=search_query)
                | Q(author__username__icontains=search_query)
            ).distinct().select_related('author', 'author__profile').order_by('-created_at')
    else:
        news_items = News.objects.all().select_related('author', 'author__profile').order_by('-created_at')

    return render(request, 'news/news_list.html', {'news_items': news_items, 'search_query': search_query})


def news_detail(request, news_id):
    news = get_object_or_404(News.objects.select_related('author', 'author__profile').annotate(
        like_count=Count('reactions', filter=Q(reactions__reaction_type='like')),
        dislike_count=Count('reactions', filter=Q(reactions__reaction_type='dislike'))
    ), id=news_id)
    file_kind = news.file_kind
    user_reaction = None
    if request.user.is_authenticated:
        user_reaction = news.reactions.filter(
            user=request.user
        ).values_list('reaction_type', flat=True).first()
    return render(request, 'news/news_detail.html', {
        'news': news,
        'file_kind': file_kind,
        'reaction_counts': {
            'like': news.like_count,
            'dislike': news.dislike_count,
        },
        'user_reaction': user_reaction,
    })