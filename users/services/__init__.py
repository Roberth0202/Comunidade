"""
Pacote de services do app users.
Re-exporta todas as funções para manter compatibilidade com imports existentes.
"""
from users.services.auth_service import (
    validate_password_strength,
    RegisterUser,
)

from users.services.email_service import (
    send_email_change_verification,
)

from users.services.follow_service import (
    get_follow_counts,
    can_view_profile,
)

from users.services.tasks import (
    deleta_usuarios_nao_verificados,
)

from users.services.notifications import (
    NotificationService,
)

__all__ = [
    # Auth
    'validate_password_strength',
    'RegisterUser',
    # Email
    'send_email_change_verification',
    # Follow
    'get_follow_counts',
    'can_view_profile',
    # Tasks
    'deleta_usuarios_nao_verificados',
    # Notifications
    'NotificationService',
]
