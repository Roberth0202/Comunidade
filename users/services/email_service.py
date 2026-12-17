"""
Serviço de email: envio de emails de verificação e troca de email.
"""
from django.conf import settings
from django.core.mail import send_mail
from django.utils.html import strip_tags
from django.template.loader import render_to_string

from users.models import EmailVerificationToken


def send_email_change_verification(user, new_email):
    """
    Envia um email de verificação para o novo email do usuário
    """
    
    EmailVerificationToken.objects.filter(user=user, is_used=False, pending_email__isnull=False).update(is_used=True)

    token = EmailVerificationToken.objects.create(user=user, pending_email=new_email)

    verify_url = f'{settings.SITE_URL}/verify-email/{token.token}/'
    
    html_content = render_to_string('email/verify_email.html', 
    {
        'user': user,
        'new_email': new_email,
        'verify_url': verify_url,
        'SITE_NAME': settings.SITE_NAME,
    })

    send_mail(
        subject = f'Confirme a alterção do seu e-mail',
        message = strip_tags(html_content),
        from_email = settings.DEFAULT_FROM_EMAIL,
        recipient_list = [new_email],
        html_message = html_content,
    )
