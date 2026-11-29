from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from core_profile.models import Profile
from .models import Post, Subscription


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
