from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.db import IntegrityError

from core_profile.models import Profile
from .models import Post, Comment, Subscription


class RecommendationForUserTests(TestCase):
    def test_includes_multiple_posts_from_a_subscribed_author(self):
        viewer = User.objects.create_user(username='viewer', password='password')
        author = User.objects.create_user(username='author', password='password')
        Profile.objects.filter(user=author).update(id=100)
        Subscription.objects.create(user=author, follower=viewer)
        first_post = Post.objects.create(author=author, title='First post', content='First')
        second_post = Post.objects.create(author=author, title='Second post', content='Second')
        self.client.force_login(viewer)

        response = self.client.get(reverse('recommendation_for_user'))

        self.assertEqual(response.status_code, 200)
        recommended_posts = list(response.context['recommended_posts'])
        self.assertEqual(
            {post.id for post in recommended_posts},
            {first_post.id, second_post.id},
        )


class CommentUniqueConstraintTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='commenter', password='password')
        self.author = User.objects.create_user(username='author', password='password')
        self.post = Post.objects.create(author=self.author, title='Test post', content='Content')
        self.client.force_login(self.user)

    def test_unique_together_prevents_duplicate_comments(self):
        """DB-level unique constraint prevents duplicate comments by same user on same post."""
        Comment.objects.create(author=self.user, post=self.post, content='First comment')
        with self.assertRaises(IntegrityError):
            Comment.objects.create(author=self.user, post=self.post, content='Second comment')

    def test_create_comment_view_redirects_on_duplicate(self):
        """Second comment attempt redirects to post_detail instead of showing error."""
        # First comment succeeds
        response = self.client.post(reverse('create_comment', args=[self.post.id]), {'content': 'First comment'})
        self.assertEqual(response.status_code, 302)  # redirect to post_detail

        # Second comment - should redirect to post_detail, not render error page
        response = self.client.post(reverse('create_comment', args=[self.post.id]), {'content': 'Second comment'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('post_detail', args=[self.post.id]))

        # Only one comment exists
        self.assertEqual(Comment.objects.filter(post=self.post, author=self.user).count(), 1)
