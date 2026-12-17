from django.urls import path
from . import views

urlpatterns = [
    # tela de login
    path('login/', views.login, name='login'),
    # tela de logout
    path('logout/', views.logout_view, name='logout'),
    # tela de cadastro
    path('cadastro/', views.cadastro, name='register'),
    # verificação de email
    path('verify-email/<uuid:token>/', views.verify_email, name='verify_email'),
    # tela de perfil
    path('perfil/<str:username>/', views.profile, name='perfil'),
    #lista de seguidores
    path('seguidores/<str:username>/', views.list_followers, name='seguidores'),
    #lista de seguindo
    path('seguindo/<str:username>/', views.list_following, name='seguindo'),  
    # tela de editar perfil
    path('editar/', views.edit_profile, name='edit_profile'),
    # tela de configurações
    path('configuracoes/', views.settings, name='settings'),
    # Notificações
    path('notification/', views.notification_list, name='notification_list'),
    # Aceitar/Recusar solicitação de seguimento
    path('notification/request/<int:request_id>/<str:action>/', views.handler_follow_requests, name='handler_follow_requests'),
    #seguir usuario
    path('follow/<int:user_id>/', views.seguir_usuario, name='seguir_usuario'),
    # deixa de seguir
    path('unfollow/<int:user_id>/', views.deixar_de_seguir, name='deixar_de_seguir'),
    # recuperação de senha
    path('password-reset/', views.password_reset, name='password_reset'),
    # confirmação de recuperação de senha
    path('password-reset-confirm/<uuid:token>/', views.password_reset_confirm, name='password_reset_confirm'),
    # enviar e-mail de redefinição de senha pelo settings (usuário logado)
    path('configuracoes/redefinir-senha/', views.settings_send_password_reset, name='settings_password_reset'),
    # API: verificar senha antes de trocar email
    path('configuracoes/verificar-senha/', views.verificar_senha_email, name='verificar_senha_email'),
    # API: solicitar troca de email (envia verificação)
    path('configuracoes/trocar-email/', views.solicitar_troca_email, name='solicitar_troca_email'),
    # API: toggle privacidade da conta
    path('configuracoes/toggle-privacy/', views.toggle_privacy, name='toggle_privacy'),
]
