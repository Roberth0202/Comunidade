from users.views.auth_views import (
    login,
    logout_view,
    cadastro,
    verify_email,
    password_reset,
    password_reset_confirm,
)

from users.views.profile_views import (
    profile,
    edit_profile,
    seguir_usuario,
    deixar_de_seguir,
    list_followers,
    list_following,
    notification_list,
    send_follow_request,
    handler_follow_requests,
)

from users.views.settings_views import (
    settings,
    verificar_senha_email,
    solicitar_troca_email,
    settings_send_password_reset,
    toggle_privacy,
)

__all__ = [
    'login',
    'logout_view',
    'cadastro',
    'verify_email',
    'password_reset',
    'password_reset_confirm',
    'profile',
    'edit_profile',
    'seguir_usuario',
    'deixar_de_seguir',
    'list_followers',
    'list_following',
    'notification_list',
    'send_follow_request',
    'handler_follow_requests',
    'settings',
    'verificar_senha_email',
    'solicitar_troca_email',
    'settings_send_password_reset',
    'toggle_privacy',
]
