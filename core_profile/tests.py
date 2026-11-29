from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import FriendRequest


class FriendProfileStateTests(TestCase):
    def setUp(self):
        self.viewer = User.objects.create_user(username='viewer', password='password')
        self.other = User.objects.create_user(username='other', password='password')
        self.client.force_login(self.viewer)
        self.profile_url = reverse('profile-view', args=[self.other.id])

    def test_profile_displays_first_and_last_name_from_user(self):
        self.viewer.first_name = 'Alex'
        self.viewer.last_name = 'Morgan'
        self.viewer.save()

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Alex')
        self.assertContains(response, 'Morgan')

    def test_friend_profile_shows_chat_instead_of_add_friend(self):
        self.viewer.profile.friends.add(self.other.profile)

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_friend'])
        self.assertContains(response, reverse('create-chat', args=[self.other.profile.id]))
        self.assertNotContains(
            response,
            reverse('request-for-friendship', args=[self.other.profile.id]),
        )

    def test_sent_request_is_shown_as_pending(self):
        friend_request = FriendRequest.objects.create(
            sender=self.viewer.profile,
            recipient=self.other.profile,
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['sent_friend_request'], friend_request)
        self.assertNotContains(
            response,
            reverse('request-for-friendship', args=[self.other.profile.id]),
        )

    def test_incoming_request_can_be_accepted_from_profile(self):
        friend_request = FriendRequest.objects.create(
            sender=self.other.profile,
            recipient=self.viewer.profile,
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['received_friend_request'], friend_request)
        self.assertContains(response, reverse('accept-friend-request', args=[friend_request.id]))


class FriendSearchStateTests(TestCase):
    def test_search_displays_only_actions_for_the_current_friend_state(self):
        viewer = User.objects.create_user(username='viewer', password='password')
        friend = User.objects.create_user(username='friend', password='password')
        pending = User.objects.create_user(username='pending', password='password')
        stranger = User.objects.create_user(username='stranger', password='password')
        viewer.profile.friends.add(friend.profile)
        FriendRequest.objects.create(sender=viewer.profile, recipient=pending.profile)
        client = self.client
        client.force_login(viewer)

        response = client.get(reverse('search-user-for-chat'), {'q': 'r'})

        self.assertEqual(response.status_code, 200)
        results = {profile.user.username: profile for profile in response.context['users']}
        self.assertTrue(results['friend'].is_friend)
        self.assertTrue(results['pending'].friend_request_sent)
        self.assertFalse(results['stranger'].is_friend)
        self.assertFalse(results['stranger'].friend_request_sent)
        self.assertEqual(
            response.content.count(
                reverse('request-for-friendship', args=[friend.profile.id]).encode()
            ),
            0,
        )
        self.assertEqual(
            response.content.count(
                reverse('request-for-friendship', args=[pending.profile.id]).encode()
            ),
            0,
        )
        self.assertEqual(
            response.content.count(
                reverse('request-for-friendship', args=[stranger.profile.id]).encode()
            ),
            1,
        )
