from users.models import Notification
from django.contrib.contenttypes.models import ContentType

class NotificationService:

    @staticmethod
    def notify(recipient, actor, notification_type,target=None):
        
        if recipient == actor:
            return None
        
        kwargs = dict(
            recipient=recipient,
            actor=actor,
            notification_type=notification_type,
        )

        if target is not None:
            kwargs['content_type'] = ContentType.objects.get_for_model(target)
            kwargs['object_id'] = target.pk

        return Notification.objects.create(**kwargs)

    @staticmethod
    def mark_all_read(user):
        user.notifications.filter(is_read=False).update(is_read=True)

    @staticmethod
    def unread_count(user):
        return user.notifications.filter(is_read=False).count()
    

        