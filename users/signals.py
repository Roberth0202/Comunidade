"""
Signals do app users: limpeza de imagens no Cloudinary ao deletar usuário.
"""
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from users.models import Follow, FollowRequest, Notification
from users.services.notifications import NotificationService
import cloudinary.uploader

from users.models import CustomUser


@receiver(post_delete, sender=CustomUser)
def deleta_imagem_ao_deletar_usuario(sender, instance, **kwargs):
    """
    Se o usuário for deletado do banco, deleta a foto dele do Cloudinary também.
    """
    if instance.avatar and hasattr(instance.avatar, 'public_id'):
        cloudinary.uploader.destroy(instance.avatar.public_id)

    if instance.capa and hasattr(instance.capa, 'public_id'):
        cloudinary.uploader.destroy(instance.capa.public_id)

@receiver(post_save, sender=Follow)
def notify_new_follow(sender, instance, created, **kwargs):
    if created:
        NotificationService.notify(
            recipient = instance.seguindo,
            actor = instance.seguidor,
            notification_type = Notification.Type.FOLLOW,
            target = instance,
        )

@receiver(post_save, sender=FollowRequest)
def notify_follow_request(sender, instance, created, **kwargs):
    if created:
        NotificationService.notify(
            recipient = instance.to_user,
            actor = instance.from_user,
            notification_type = Notification.Type.FOLLOW_REQUEST,
            target = instance,
        )
    # Pedido aceito
    elif instance.status == 'accepted':
        NotificationService.notify(
            recipient = instance.from_user,
            actor = instance.to_user,
            notification_type = Notification.Type.FOLLOW_ACCEPTED,
            target = instance,
        )
    
    