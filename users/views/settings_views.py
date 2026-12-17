"""
Views de configurações: settings de conta, APIs de troca de email, redefinição de senha via settings.
"""
from django.conf import settings as django_settings
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required
from django.utils.html import strip_tags
from django.db import IntegrityError
from django.template.loader import render_to_string
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.http import JsonResponse
import cloudinary.uploader
import json
import re

from users.models import CustomUser, PasswordResetToken
from users.services import send_email_change_verification


# ----------------------------------------- PAGINA DE CONFIGURAÇÕES ----------------------------------------
def settings(request):
    user = request.user
    
    if request.method == "POST":
        new_username = request.POST.get('username', '').strip()
        
        # Verifica se o usuario quer mudar de nome e se o novo nome ja existe
        if new_username and new_username != user.username:
            if not re.match(r'^[\w._-]+$', new_username):
                messages.error(request, 'O @ do usuário não pode conter espaços e caracteres especiais (Use apenas letras, números e hifens).')
            elif CustomUser.objects.filter(username=new_username).exists():
                messages.error(request, 'Este nome de usuário já está em uso por outra pessoa.')
            else:
                user.username = new_username
                
        user.bio = request.POST.get('bio', user.bio)
        
        # Salva o Nome de Exibição (display_name), tratando caso venha vazio
        new_display_name = request.POST.get('first_name')
        if new_display_name is not None:
            new_display_name = new_display_name.strip()
            # Impede salvar strings literal 'None' ou vazias
            if new_display_name.lower() == 'none' or not new_display_name:
                user.display_name = None
            else:
                user.display_name = new_display_name
        if request.FILES.get('avatar'):
            if user.avatar and hasattr(user.avatar, 'public_id') and user.avatar.public_id:
                try:
                    cloudinary.uploader.destroy(user.avatar.public_id)
                except Exception:
                    pass
            user.avatar = request.FILES.get('avatar')
            
        try:
            user.save()
            messages.success(request, 'Perfil atualizado com sucesso!')
        except IntegrityError:
            messages.error(request, 'Erro ao atualizar o perfil. Verifique os dados.')

    new_email = request.POST.get('email', '').strip().lower()
    if new_email and new_email != user.email:
        if CustomUser.objects.filter(email=new_email).exclude(pk=user.pk):
            messages.error(request, 'Este email já está cadastrado.')
        else:
            send_email_change_verification(user, new_email)
            messages.info(request, f'Um email de confirmação foi enviado para {new_email}')
        return redirect('settings')

    return render(request, 'settings.html')

# -------------------------------- API: VERIFICAR SENHA ANTES DE TROCAR EMAIL --------------------------------
@login_required(login_url='login')
@require_POST
def verificar_senha_email(request):
    """Recebe JSON com {password}, verifica se é a senha correta do usuário."""
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Requisição inválida.'}, status=400)

    password = data.get('password', '')
    if not password:
        return JsonResponse({'ok': False, 'error': 'Digite sua senha.'}, status=400)

    if request.user.check_password(password):
        return JsonResponse({'ok': True})
    return JsonResponse({'ok': False, 'error': 'Senha incorreta. Tente novamente.'}, status=401)


# -------------------------------- API: SOLICITAR TROCA DE EMAIL --------------------------------
@login_required(login_url='login')
@require_POST
def solicitar_troca_email(request):
    """Recebe JSON com {new_email}, valida e envia o e-mail de verificação."""
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Requisição inválida.'}, status=400)

    user = request.user
    new_email = data.get('new_email', '').strip().lower()

    if not new_email or '@' not in new_email:
        return JsonResponse({'ok': False, 'error': 'E-mail inválido.'}, status=400)

    if new_email == user.email:
        return JsonResponse({'ok': False, 'error': 'Este já é o seu e-mail atual.'}, status=400)

    if CustomUser.objects.filter(email=new_email).exclude(pk=user.pk).exists():
        return JsonResponse({'ok': False, 'error': 'Este e-mail já está em uso.'}, status=400)

    send_email_change_verification(user, new_email)
    return JsonResponse({
        'ok': True,
        'message': f'Confirmação enviada para {new_email}. Verifique sua caixa de entrada.'
    })

# ----------------------------------------- REDEFINIR SENHA VIA SETTINGS ----------------------------------------
@login_required(login_url='login')
@require_POST
def settings_send_password_reset(request):
    user = request.user
    
    # Remove tokens antigos do usuário para evitar acúmulo
    PasswordResetToken.objects.filter(user=user).delete()
    
    token = PasswordResetToken.objects.create(user=user)
    password_reset_url = f'{django_settings.SITE_URL}/password-reset-confirm/{token.token}/'
    
    html_content = render_to_string('email/password_reset_email.html', {
        'user': user,
        'password_reset_url': password_reset_url,
        'SITE_NAME': django_settings.SITE_NAME,
        'SITE_URL': django_settings.SITE_URL,
    })
    
    text_content = strip_tags(html_content)
    
    send_mail(
        subject="Redefinição de senha",
        message=text_content,
        from_email=django_settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=html_content,
    )
    
    messages.success(request, f'Um link de redefinição de senha foi enviado para {user.email}.')
    return redirect('settings')


# ----------------------------------------- API: TOGGLE PRIVACIDADE ----------------------------------------
@login_required(login_url='login')
@require_POST
def toggle_privacy(request):
    """Alterna o estado de privacidade da conta do usuário."""
    user = request.user
    user.is_private = not user.is_private
    user.save(update_fields=['is_private'])
    return JsonResponse({
        'ok': True,
        'is_private': user.is_private,
    })
