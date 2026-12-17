from django.db import transaction
from django.db.models import F
from django.core.exceptions import ValidationError

from .models import Post, Comments, Like, Bookmark, CommentLike


class PostService:
    """Serviço responsável por todas as operações de Post."""

    @staticmethod
    @transaction.atomic
    def criar(author, content, image=None, video=None, external_link=None):
        """Cria um novo post."""
        return Post.objects.create(
            author=author,
            content=content,
            image=image,
            video=video,
            external_link=external_link or ''
        )

    @staticmethod
    @transaction.atomic
    def deletar(post_id, user):
        """Deleta um post. Apenas o autor pode deletar."""
        post = Post.objects.get(id=post_id)
        if post.author != user:
            raise PermissionError("Você não tem permissão para deletar este post.")
        post.delete()

    @staticmethod
    def toggle_curtir(post_id, user):
        """Curte ou descurte um post. Retorna True se curtiu, False se descurtiu.

        Usa transação atômica com select_for_update para evitar race conditions.
        """
        with transaction.atomic():
            # Lock a linha do post para evitar concorrência
            post = Post.objects.select_for_update().get(id=post_id)
            
            # Tenta criar ou deletar o like na mesma transação
            like, created = Like.objects.get_or_create(
                user=user, 
                post_id=post_id
            )
            
            if created:
                # Foi curtido - incrementa
                Post.objects.filter(id=post_id).update(likes_count=F('likes_count') + 1)
                return True
            else:
                # Já existia - descurte
                like.delete()
                Post.objects.filter(id=post_id).update(likes_count=F('likes_count') - 1)
                return False

    @staticmethod
    def toggle_salvar(post_id, user):
        """Salva ou remove um post dos salvos. Retorna True se salvou, False se removeu."""
        try:
            Bookmark.objects.create(user=user, post_id=post_id)
            return True
        except Exception:
            with transaction.atomic():
                Bookmark.objects.filter(user=user, post_id=post_id).delete()
                return False

    @staticmethod
    @transaction.atomic
    def compartilhar(post_id):
        """Incrementa o contador de compartilhamentos."""
        Post.objects.filter(id=post_id).update(shares_count=F('shares_count') + 1)

    @staticmethod
    def is_curtido(post_id, user):
        """Verifica se o usuário curtiu o post."""
        return Like.objects.filter(user=user, post_id=post_id).exists()

    @staticmethod
    def is_salvo(post_id, user):
        """Verifica se o usuário salvou o post."""
        return Bookmark.objects.filter(user=user, post_id=post_id).exists()


class CommentService:
    """Serviço responsável por todas as operações de Comentário."""

    @staticmethod
    @transaction.atomic
    def criar(post, author, content, image=None, video=None, external_link=None, parent_comment=None, reply_to=None):
        """
        Cria um novo comentário e atualiza o contador do post atomicamente.
        
        Estilo Instagram: apenas 1 nível de respostas (flat).
        - Resposta a comentário principal (level 0): parent_comment = root, reply_to = autor do root
        - Resposta a resposta (level 1): parent_comment = root (avô), reply_to = autor do pai direto
        """
        # Se está respondendo a uma resposta, achatar para nível 1 (estilo Instagram)
        if parent_comment and parent_comment.parent_comment_id:
            # parent_comment é uma resposta (level=1)
            # O novo comentário será level=1 com parent_comment = root (avô)
            reply_to = parent_comment.author  # @menção para quem escreveu a resposta
            parent_comment = parent_comment.parent_comment  # Achata: parent vira o root
        elif parent_comment and reply_to is None:
            # Resposta direta a comentário principal (level=0 -> level=1)
            reply_to = parent_comment.author
        
        comentario = Comments.objects.create(
            post=post,
            author=author,
            content=content,
            image=image,
            video=video,
            external_link=external_link or '',
            parent_comment=parent_comment,
            reply_to=reply_to
        )
        Post.objects.filter(id=post.id).update(comments_count=F('comments_count') + 1)
        return comentario

    @staticmethod
    @transaction.atomic
    def deletar(comment_id, user):
        """Deleta um comentário e decrementa o contador do post."""
        comment = Comments.objects.get(id=comment_id)
        if comment.author != user:
            raise PermissionError("Você não tem permissão para deletar este comentário.")
        post_id = comment.post_id
        # Count this comment + all nested replies that will be cascade-deleted
        total_deleted = 1 + comment.replies.count()
        comment.delete()
        Post.objects.filter(id=post_id).update(comments_count=F('comments_count') - total_deleted)


    @staticmethod
    def toggle_curtir(comment_id, user):
        """Curte ou descurte um comentário. Retorna True se curtiu, False se descurtiu."""
        with transaction.atomic():
            comment = Comments.objects.select_for_update().get(id=comment_id)

            like, created = CommentLike.objects.get_or_create(
                user=user,
                comment_id=comment_id
            )

            if created:
                Comments.objects.filter(id=comment_id).update(likes_count=F('likes_count') + 1)
                return True
            else:
                like.delete()
                Comments.objects.filter(id=comment_id).update(likes_count=F('likes_count') - 1)
                return False