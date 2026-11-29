from django.urls import re_path

from . import consumers

websocket_urlpatterns = [
    re_path(r"ws/notifications/$", consumers.NotificationConsumer.as_asgi()),
    re_path(r"ws/chat/(?P<chat_id>\d+)/$", consumers.ChatConsumer.as_asgi()),
    re_path(r"ws/post/(?P<post_id>\d+)/reactions/$", consumers.PostReactionConsumer.as_asgi()),
    re_path(r"ws/news/(?P<news_id>\d+)/reactions/$", consumers.NewsReactionConsumer.as_asgi()),
]
