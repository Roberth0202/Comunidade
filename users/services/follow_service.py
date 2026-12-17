"""
Serviço de seguidores: contagens e permissões de visualização de perfil.
"""
from users.models import CustomUser, Follow


def get_follow_counts(user):
    if not user.is_authenticated:
        return {'seguindo': 0, 'seguidores': 0}

    # 'seguindo' is the number of users `user` is following
    seguindo = Follow.objects.filter(seguidor=user).count()
    # 'seguidores' is the number of followers of `user`
    seguidores = Follow.objects.filter(seguindo=user).count()
    return {
        'seguindo': seguindo,
        'seguidores': seguidores
    }


def can_view_profile(viewer, target_user):
    """
    Retorna True se `viewer` tem permissão de ver o perfil de `target_user`.
    
    Regras:
    - Qualquer um pode ver contas públicas
    - O próprio dono sempre vê seu perfil
    - Contas privadas só são visíveis para seguidores aprovados
    """
    if viewer == target_user:
        return True
    if not target_user.is_private:
        return True
    
    return Follow.objects.filter(seguidor=viewer, seguindo=target_user).exists()
