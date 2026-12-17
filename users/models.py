from operator import index
from django.contrib.auth.models import AbstractUser
import uuid
from datetime import timedelta
from django.utils import timezone
from django.db import models
from django.core.validators import RegexValidator
from cloudinary.models import CloudinaryField
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey

# Usuario personalizado para a rede social
class CustomUser(AbstractUser):
    display_name = models.CharField(max_length=50, blank=True, null=True)
    username = models.CharField(
        max_length=30,
        unique=True,
        validators=[RegexValidator(
            regex=r'^[\w._-]+$',
            message='O nome de usuário pode conter letras, números, underscores, pontos e hifens.',
            code='invalid'
        )],
        error_messages={
            'unique': "Um usuário com este nome já existe.",
        }
    )
    uid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True,)
    email = models.EmailField(unique=True, verbose_name='Email')
    bio = models.TextField(max_length=160, blank=True)
    avatar = CloudinaryField('avatar', folder='avatars', blank=True)
    capa = CloudinaryField('capa', folder='capas', blank=True, null=True)
    data_nascimento = models.DateField(null=False, blank=False, verbose_name='Data de Nascimento')
    e_verificado = models.BooleanField(default=False, verbose_name='Email Verificado')
    is_private = models.BooleanField(default=False, verbose_name='Conta Privada')
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'data_nascimento']
    # No AbstractUser ja tem o campo (username, email, password,first_name,
    # last_name, date_joined, is_active, is_staff, is_superuser, last_login)
    
    def __str__(self):
        return self.username    

    class Meta:
        verbose_name = 'Usuário'
        verbose_name_plural = 'Usuários'
        ordering = ['-date_joined']


class EmailVerificationToken(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE) # user: Relaciona o token com o usuário (ForeignKey: Chave estrangeira, on_delete=models.CASCADE: Se o usuário for deletado, deleta também os tokens relacionados)
    token = models.UUIDField(default=uuid.uuid4, unique=True) # UUID: Gera identificador único tipo a1b2c3d4-e5f6-7890-abcd-ef1234567890, default=uuid.uuid4: Gera automaticamente quando criar o token , unique=True: Garante que não existam tokens duplicados
    created_at = models.DateTimeField(auto_now_add=True) # created_at: Salva automaticamente quando o token é criado
    expires_at = models.DateTimeField() # expires_at: Definido manualmente (veremos no save())
    is_used = models.BooleanField(default=False) # is_used: Indica se o token já foi usado, e impedir que seja reutilizado
    pending_email = models.EmailField(null=True, blank=True)

    # Define o tempo de expiração do token (24 horas)
    def save(self, *args, **kwargs): 
        if not self.expires_at:
            # Se o campo expires_at não estiver definido, define como 24 horas a partir do momento atual
            self.expires_at = timezone.now() + timedelta(hours=24) 
        super().save(*args, **kwargs) # Chama o método save() da classe pai para salvar o objeto no banco de dados
    
    # Propriedade para verificar se o token está expirado
    @property 
    def is_expired(self):
        return timezone.now() > self.expires_at # Retorna True se o token estiver expirado, caso contrário, retorna False
    
    class Meta:
        ordering = ['-created_at']

class FollowRequest(models.Model):
    """
    Representa um pedido de seguir. Em contas públicas, o follow é direto.
    Em contas privadas, precisa de aprovação — por isso esse modelo existe.
    """
    STATUS_CHOICES = [
        ('pending', 'Pendente'),
        ('accepted', 'Aceito'),
        ('rejected', 'Recusado'),
    ]
    from_user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='sent_requests')
    to_user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='received_requests')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('from_user', 'to_user')

    def __str__(self):
        return f'{self.from_user} -> {self.to_user} : {self.status}'
    
class Follow(models.Model):
    seguidor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='seguidores')
    seguindo = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='seguindo')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        # Garante que um usuário não possa seguir o mesmo usuário mais de uma vez
        constraints = [
            models.UniqueConstraint(fields=['seguidor', 'seguindo'], name='unique_relacionamento')
        ]
        # Ordena por data de criação
        ordering = ['-created_at']
        
        verbose_name = 'Seguir'
        verbose_name_plural = 'Seguir'

class PasswordResetToken(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    token = models.UUIDField(default=uuid.uuid4, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_user = models.BooleanField(default=False)
    
    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(hours=1)
        super().save(*args, **kwargs)
        
    @property
    def is_expired(self):
        return timezone.now() > self.expires_at
    
    class Meta:
        ordering = ['-created_at']

class Notification(models.Model):

    class Type(models.TextChoices):
        FOLLOW          = 'follow',                   'Seguiu você'
        FOLLOW_REQUEST  = 'follow_request',           'Pedido de seguir'
        FOLLOW_ACCEPTED = 'follow_accepted',          'Pedido aceito'
        LIKE            = 'like',                     'Curtiu seu post'
        COMMENT         = 'comment',                  'Comentou no seu post'
        MENTION         = 'post_tag',                 'Mencionou você'
        
    recipient = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='notifications')
    actor     = models.ForeignKey(CustomUser, on_delete=models.CASCADE)

    notification_type = models.CharField(max_length=20, choices=Type.choices)
    
    content_type   = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    object_id      = models.PositiveIntegerField(null=True, blank=True)
    target         = GenericForeignKey('content_type', 'object_id')

    is_read    = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)     

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
            models.Index(fields=['content_type', 'object_id']),
        ]

    def __str__(self):
        return f'{self.recipient} - {self.notification_type} - {self.actor}'
