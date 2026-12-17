"""
Tasks periódicas (futuro Celery).
"""
from django.utils import timezone
from datetime import timedelta

from users.models import CustomUser


def deleta_usuarios_nao_verificados():
    """Deleta usuários não verificados depois de 7 dias."""
    
    # calcula uma data 7 dias atrás
    sete_dias_atras = timezone.now() - timedelta(days=7)
    
    # filtra os usuários que não verificaram o email e foram criados a mais de 7 dias   
    usuarios_nao_verificados = CustomUser.objects.filter(
        e_verificado=False, 
        date_joined__lte=sete_dias_atras) # __lte = "less than or equal" (menor ou igual)
    
    count = usuarios_nao_verificados.count() # conta quantos usuários serão deletados
    usuarios_nao_verificados.delete()
    return f'Deletados {count} usuários não verificados.'
