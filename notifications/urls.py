from django.urls import path
from .views import (
    UserNotificationsView, UnreadNotificationsView, MarkNotificationReadView,
    MarkAllReadView, DeleteNotificationView, NotificationPreferenceView,
    NotificationStatsView
)

urlpatterns = [
    path('', UserNotificationsView.as_view(), name='user_notifications'),
    path('unread/', UnreadNotificationsView.as_view(), name='unread_notifications'),
    path('<int:notification_id>/read/', MarkNotificationReadView.as_view(), name='mark_notification_read'),
    path('read-all/', MarkAllReadView.as_view(), name='mark_all_read'),
    path('<int:notification_id>/delete/', DeleteNotificationView.as_view(), name='delete_notification'),
    path('preferences/', NotificationPreferenceView.as_view(), name='notification_preferences'),
    path('stats/', NotificationStatsView.as_view(), name='notification_stats'),
]
