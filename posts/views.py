from django.http import JsonResponse
import logging
from django.core.paginator import Paginator
from django.db.models import Count, F
from django.db.models.functions import Coalesce

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from users.models import Follow
from users.services import get_follow_counts

from .models import Post, Like, Bookmark, CommentLike, Comments
from .services import PostService, CommentService

logger = logging.getLogger(__name__)


# pagina feed para ver todos os posts
@login_required(login_url='login')
def feed_view(request):

    # cria um post do usuario logado
    if request.method == 'POST':
        # pega o conteudo do post
        content = request.POST.get('content')
        image = request.FILES.get('image')
        video = request.FILES.get('video')
        external_link = request.POST.get('link')

        if not content and not image and not video and not external_link:
            messages.error(request, "O post não pode ser completamente vazio!", extra_tags='alert-danger-post')
            return redirect('home')

        # cria um novo post
        try:
            PostService.criar(
                author=request.user,
                content=content,
                image=image,
                video=video,
                external_link=external_link
            )
            messages.success(request, 'Post criado com sucesso!', extra_tags='alert-success-post')
            return redirect('home')
        except Exception as e:
            logger.error(f"Erro ao criar post para {request.user.username}: {e}", exc_info=True)
            messages.error(request, f'Erro ao criar o post', extra_tags='alert-danger-post')
            return redirect('home')

    following_ids = Follow.objects.filter(
        seguidor=request.user
    ).values_list('seguindo_id', flat=True)

    posts = Post.objects.select_related('author').filter(
        author__id__in=[*following_ids, request.user.id]
    ).order_by('-created_at')

    follow_data = get_follow_counts(request.user)

    liked_post_ids = set(
        Like.objects.filter(user=request.user, post__in=posts).values_list('post_id', flat=True)
    )

    bookmarked_post_ids = set(
        Bookmark.objects.filter(user=request.user, post__in=posts).values_list('post_id', flat=True)
    )

    context = {
        'posts': posts,
        'seguindo': follow_data['seguindo'],
        'seguidores': follow_data['seguidores'],
        'liked_post_ids': liked_post_ids,
        'bookmarked_post_ids': bookmarked_post_ids,
    }

    return render(request, 'feed.html', context)


# pagina dos posts do usuario, que contem os comentarios e o post
@login_required(login_url='login')
def post_detail(request, username, post_id):
    # 1. Busca o post — retorna 404 se não existir
    post = get_object_or_404(Post.objects.select_related('author'), id=post_id)

    # 2. Verifica autorização para contas privadas
    if post.author.is_private and post.author != request.user:
        is_following = Follow.objects.filter(
            seguidor=request.user, seguindo=post.author
        ).exists()
        if not is_following:
            return redirect('perfil', username=post.author.username)

    if request.method == 'POST':
        # pega o conteudo do comentario
        content = request.POST.get('content')
        comment_image = request.FILES.get('image')
        comment_video = request.FILES.get('video')
        comment_link = request.POST.get('link')

        # verifica se o comentario esta vazio
        if not content and not comment_image and not comment_video and not comment_link:
            messages.error(request, "Comentário vazio!", extra_tags='alert-danger-post')
            return redirect('post_detail', username=username, post_id=post_id)

        # cria um novo comentario
        CommentService.criar(
            post=post,
            author=request.user,
            content=content,
            image=comment_image,
            video=comment_video,
            external_link=comment_link
        )

        return redirect('post_detail', username=username, post_id=post_id)

    # Query base: comentários principais (level 0) com anotações
    comments_qs = post.comments.select_related('author').filter(
        parent_comment__isnull=True
    ).annotate(
        replies_count=Count('replies', distinct=True),
        likes_count_annotated=Coalesce(F('likes_count'), 0)
    ).order_by('-created_at')

    # Paginação: 20 comentários por página
    paginator = Paginator(comments_qs, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    comments_list = list(page_obj.object_list)

    # IDs dos posts curtidos/salvos pelo viewer
    liked_post_ids = set()
    bookmarked_post_ids = set()
    if Like.objects.filter(user=request.user, post=post).exists():
        liked_post_ids.add(post.id)
    if Bookmark.objects.filter(user=request.user, post=post).exists():
        bookmarked_post_ids.add(post.id)

    # IDs dos comentarios curtidos pelo viewer
    liked_comment_ids = set(
        CommentLike.objects.filter(
            user=request.user,
            comment__in=comments_list
        ).values_list('comment_id', flat=True)
    )

    context = {
        'post': post,
        'comments': comments_list,
        'page_obj': page_obj,
        'liked_post_ids': liked_post_ids,
        'bookmarked_post_ids': bookmarked_post_ids,
        'liked_comment_ids': liked_comment_ids,
    }

    return render(request, 'post_detail.html', context)


@login_required(login_url='login')
def toggle_like(request, post_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método não permitido'}, status=405)

    try:
        post = get_object_or_404(Post, id=post_id)
        liked = PostService.toggle_curtir(post_id, request.user)
        post.refresh_from_db()  # Atualiza likes_count do banco

        return JsonResponse({
            'liked': liked,
            'likes_count': post.likes_count
        })
    except Post.DoesNotExist:
        return JsonResponse({'error': 'Post não encontrado'}, status=404)
    except Exception as e:
        logger.error(f"Erro ao processar like no post {post_id}: {e}", exc_info=True)
        return JsonResponse({'error': 'Erro interno do servidor'}, status=500)


@login_required(login_url='login')
def toggle_bookmark(request, post_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método não permitido'}, status=405)

    try:
        post = get_object_or_404(Post, id=post_id)
        saved = PostService.toggle_salvar(post_id, request.user)

        return JsonResponse({
            'saved': saved
        })
    except Post.DoesNotExist:
        return JsonResponse({'error': 'Post não encontrado'}, status=404)
    except Exception as e:
        logger.error(f"Erro ao processar bookmark no post {post_id}: {e}", exc_info=True)
        return JsonResponse({'error': 'Erro interno do servidor'}, status=500)


@login_required(login_url='login')
def delete_post(request, post_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método não permitido'}, status=405)

    try:
        post = get_object_or_404(Post, id=post_id)

        # Verifica se o usuário é o autor do post
        if post.author != request.user:
            return JsonResponse({'error': 'Você não tem permissão para deletar este post'}, status=403)

        post.delete()

        return JsonResponse({
            'success': True,
            'message': 'Post deletado com sucesso'
        })
    except Post.DoesNotExist:
        return JsonResponse({'error': 'Post não encontrado'}, status=404)
    except Exception as e:
        logger.error(f"Erro ao deletar post {post_id}: {e}", exc_info=True)
        return JsonResponse({'error': 'Erro interno do servidor'}, status=500)


@login_required(login_url='login')
def delete_comment(request, comment_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método não permitido'}, status=405)

    try:
        comment = get_object_or_404(Comments, id=comment_id)

        # Verifica se o usuário é o autor do comentário
        if comment.author != request.user:
            return JsonResponse({'error': 'Você não tem permissão para deletar este comentário'}, status=403)

        post_id = comment.post.id
        parent_comment_id = comment.parent_comment_id

        # Usa o service para decrementar o contador corretamente
        CommentService.deletar(comment_id, request.user)

        # Atualiza contador de comentários do post
        post = get_object_or_404(Post, id=post_id)
        post.refresh_from_db()

        response_data = {
            'success': True,
            'message': 'Comentário deletado com sucesso',
            'comments_count': post.comments_count,
        }

        # Se era uma resposta, retorna também o contador atualizado do pai
        if parent_comment_id:
            parent = get_object_or_404(Comments, id=parent_comment_id)
            response_data['parent_comment_id'] = parent_comment_id
            response_data['replies_count'] = parent.replies.count()

        return JsonResponse(response_data)
    except Comments.DoesNotExist:
        return JsonResponse({'error': 'Comentário não encontrado'}, status=404)
    except Exception as e:
        logger.error(f"Erro ao deletar comentário {comment_id}: {e}", exc_info=True)
        return JsonResponse({'error': 'Erro interno do servidor'}, status=500)


@login_required(login_url='login')
def create_comment(request, post_id):
    """Cria um comentário via AJAX, retorna o HTML do comentário para inserção no DOM."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método não permitido'}, status=405)

    try:
        post = get_object_or_404(Post, id=post_id)

        # Verifica autorização para contas privadas
        if post.author.is_private and post.author != request.user:
            is_following = Follow.objects.filter(
                seguidor=request.user, seguindo=post.author
            ).exists()
            if not is_following:
                return JsonResponse({'error': 'Perfil privado'}, status=403)

        content = request.POST.get('content', '').strip()
        comment_image = request.FILES.get('image')
        comment_video = request.FILES.get('video')
        comment_link = request.POST.get('link', '').strip()

        # Validação
        if not content and not comment_image and not comment_video and not comment_link:
            return JsonResponse({'error': 'Comentário vazio!'}, status=400)

        # Cria o comentário
        comment = CommentService.criar(
            post=post,
            author=request.user,
            content=content,
            image=comment_image,
            video=comment_video,
            external_link=comment_link
        )

        # Atualiza o objeto post com o contador real do banco
        post.refresh_from_db()

        # Renderiza o HTML do comentário
        from django.template.loader import render_to_string
        liked_comment_ids = set(
            CommentLike.objects.filter(
                user=request.user,
                comment=comment
            ).values_list('comment_id', flat=True)
        )
        comment_html = render_to_string('partials/comment_card.html', {
            'comment': comment,
            'user': request.user,
            'liked_comment_ids': liked_comment_ids,
        }, request=request)

        return JsonResponse({
            'success': True,
            'comment_html': comment_html,
            'comments_count': post.comments_count,
            'has_more_comments': post.comments.count() > 20,  # paginação de 20
        })

    except Post.DoesNotExist:
        return JsonResponse({'error': 'Post não encontrado'}, status=404)
    except Exception as e:
        logger.error(f"Erro ao criar comentário no post {post_id}: {e}", exc_info=True)
        return JsonResponse({'error': 'Erro interno do servidor'}, status=500)


@login_required(login_url='login')
def toggle_comment_like(request, comment_id):
    """Curte ou descurte um comentário via AJAX."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método não permitido'}, status=405)

    try:
        comment = get_object_or_404(Comments, id=comment_id)
        liked = CommentService.toggle_curtir(comment_id, request.user)
        comment.refresh_from_db()

        return JsonResponse({
            'liked': liked,
            'likes_count': comment.likes_count
        })
    except Comments.DoesNotExist:
        return JsonResponse({'error': 'Comentário não encontrado'}, status=404)
    except Exception as e:
        logger.error(f"Erro ao processar like no comentário {comment_id}: {e}", exc_info=True)
        return JsonResponse({'error': 'Erro interno do servidor'}, status=500)


@login_required(login_url='login')
def create_reply(request, comment_id):
    """Cria uma resposta a um comentário via AJAX, retorna o HTML da resposta para inserção no DOM."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método não permitido'}, status=405)

    try:
        parent_comment = get_object_or_404(Comments, id=comment_id)
        post = parent_comment.post

        # Verifica autorização para contas privadas
        if post.author.is_private and post.author != request.user:
            is_following = Follow.objects.filter(
                seguidor=request.user, seguindo=post.author
            ).exists()
            if not is_following:
                return JsonResponse({'error': 'Perfil privado'}, status=403)

        content = request.POST.get('content', '').strip()
        reply_image = request.FILES.get('image')
        reply_video = request.FILES.get('video')
        reply_link = request.POST.get('link', '').strip()

        # Validação
        if not content and not reply_image and not reply_video and not reply_link:
            return JsonResponse({'error': 'Resposta vazia!'}, status=400)

        # Cria a resposta - o service já trata achatamento se for resposta a resposta
        reply = CommentService.criar(
            post=post,
            author=request.user,
            content=content,
            image=reply_image,
            video=reply_video,
            external_link=reply_link,
            parent_comment=parent_comment
        )

        # Atualiza o objeto post com o contador real do banco
        post.refresh_from_db()

        # Renderiza o HTML da resposta usando o partial reutilizável
        from django.template.loader import render_to_string
        reply_html = render_to_string('partials/reply.html', {
            'reply': reply,
            'user': request.user,
            'liked_comment_ids': set(),
        }, request=request)

        # Atualiza o contador de respostas do comentário pai (após possível achatamento)
        actual_parent = reply.parent_comment
        actual_parent.refresh_from_db()

        return JsonResponse({
            'success': True,
            'reply_id': reply.id,
            'reply_html': reply_html,
            'comments_count': post.comments_count,
            'parent_comment_id': actual_parent.id,
            'replies_count': actual_parent.replies.count(),
        })

    except Comments.DoesNotExist:
        return JsonResponse({'error': 'Comentário não encontrado'}, status=404)
    except Exception as e:
        logger.error(f"Erro ao criar resposta no comentário {comment_id}: {e}", exc_info=True)
        return JsonResponse({'error': 'Erro interno do servidor'}, status=500)


@login_required(login_url='login')
def load_replies(request, comment_id):
    """Carrega respostas de um comentário via AJAX (paginado 10 por vez)."""
    if request.method != 'GET':
        return JsonResponse({'error': 'Método não permitido'}, status=405)

    try:
        parent_comment = get_object_or_404(Comments, id=comment_id)

        # Verifica autorização para contas privadas
        if parent_comment.post.author.is_private and parent_comment.post.author != request.user:
            is_following = Follow.objects.filter(
                seguidor=request.user, seguindo=parent_comment.post.author
            ).exists()
            if not is_following:
                return JsonResponse({'error': 'Perfil privado'}, status=403)

        # Respostas: sempre da mais antiga para a mais nova
        replies_qs = parent_comment.replies.select_related('author', 'reply_to').annotate(
            replies_count=Count('replies', distinct=True),
            likes_count_annotated=Coalesce(F('likes_count'), 0)
        ).order_by('created_at')

        # Paginação: 10 respostas por página
        paginator = Paginator(replies_qs, 10)
        page_number = request.GET.get('page', 1)
        page_obj = paginator.get_page(page_number)

        # Renderiza cada resposta usando o partial reutilizável
        from django.template.loader import render_to_string
        
        # IDs das respostas curtidas pelo viewer
        reply_ids = [reply.id for reply in page_obj.object_list]
        liked_reply_ids = set(
            CommentLike.objects.filter(
                user=request.user,
                comment__in=reply_ids
            ).values_list('comment_id', flat=True)
        )
        
        replies = []
        for reply in page_obj.object_list:
            reply_html = render_to_string('partials/reply.html', {
                'reply': reply,
                'user': request.user,
                'liked_comment_ids': liked_reply_ids,
            }, request=request)
            replies.append({
                'id': reply.id,
                'html': reply_html,
            })

        return JsonResponse({
            'success': True,
            'replies': replies,
            'has_next': page_obj.has_next(),
            'next_page': page_obj.next_page_number() if page_obj.has_next() else None,
            'total_replies': paginator.count,
        })

    except Comments.DoesNotExist:
        return JsonResponse({'error': 'Comentário não encontrado'}, status=404)
    except Exception as e:
        logger.error(f"Erro ao carregar respostas do comentário {comment_id}: {e}", exc_info=True)
        return JsonResponse({'error': 'Erro interno do servidor'}, status=500)