"""
Views de perfil: perfil público, edição, seguidores e seguindo.
"""
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.db.models import Count, Exists, OuterRef
from users.services import can_view_profile
from users.models import CustomUser, Follow, FollowRequest
from users.forms import EditUserForm
from users.services import NotificationService
from posts.models import Post, Like, Bookmark

# ------------------------------------------- SISTEMA DE SEGUIDOR ----------------------------------------
@login_required(login_url='login')
@require_POST
def seguir_usuario(request, user_id):
    user_to_follow = get_object_or_404(CustomUser, pk=user_id)
    
    usuario_logado = request.user
    
    if usuario_logado == user_to_follow:
        return redirect('perfil', username=user_to_follow.username)
    
    # Se a conta for privada, cria solicitação em vez de follow direto
    if user_to_follow.is_private:
        FollowRequest.objects.get_or_create(
            from_user=usuario_logado,
            to_user=user_to_follow,
            defaults={'status': 'pending'}
        )
    else:
        Follow.objects.get_or_create(
            seguidor=usuario_logado,
            seguindo=user_to_follow
        )
    
    return redirect('perfil', username=user_to_follow.username)

@login_required(login_url='login')
@require_POST
def deixar_de_seguir(request, user_id):
    user_to_unfollow = get_object_or_404(CustomUser, pk=user_id)
    
    usuario_logado = request.user
    
    if usuario_logado == user_to_unfollow:
        return redirect('perfil', user_id=user_to_unfollow.pk)
    
    relacionamento = Follow.objects.filter(
        seguidor=usuario_logado,
        seguindo=user_to_unfollow
    )
    
    if relacionamento.exists():
        relacionamento.delete()
    
    return redirect('perfil', username=user_to_unfollow.username)

# --------------------------------------------- PAGINA DE PERFIL ----------------------------------------
@login_required(login_url='login')
def profile(request, username):
    user_logado = request.user

    target_user = get_object_or_404(CustomUser, username__iexact=username)

    follow_status = None

    # CRIAR VERIFICAÇÃO DE STATUS SE O USUÁRIO LOGADO ESTÁ SEGUINDO O DONO DO PERFIL
    
    if not can_view_profile(user_logado, target_user):
        # Perfil privado: verificar se há solicitação pendente
        has_pending_request = FollowRequest.objects.filter(
            from_user=user_logado,
            to_user=target_user,
            status='pending'
        ).exists()

        # Contagens de seguidores/seguindo do target_user
        num_seguindo = Follow.objects.filter(seguidor=target_user).count()
        num_seguidores = Follow.objects.filter(seguindo=target_user).count()

        return render(request, 'private_profile.html', {
            'target_user': target_user,
            'has_pending_request': has_pending_request,
            'num_seguindo': num_seguindo,
            'num_seguidores': num_seguidores,
        })

    # --- Otimização 1: Subquery com Exists ---
    # Preparamos uma subquery para checar se o user_logado
    # segue o usuário do perfil (OuterRef se refere à query principal)
    is_following_subquery = Follow.objects.filter(
        seguidor = user_logado,
        seguindo = OuterRef('pk') # 'pk/primery key' é do CustomUser da query principal
    )  # retorna True se o user_logado segue o usuário do perfil, False caso contrário
    
    # --- A GRANDE QUERY OTIMIZADA ---
    # Buscamos o usuário pelo username, ao mesmo tempo, anotamos (adicionamos) 
    # as contagens e o status de "seguir" nele.
    perfil_user = get_object_or_404(
        CustomUser.objects.annotate(
            # Contagem de quantos ELES seguem
            following_count = Count('seguidores', distinct=True),
            # Contagem de quantos OS seguem
            follows_count = Count('seguindo', distinct=True),
            # Booleano: o user_logado segue este perfil?
            is_following = Exists(is_following_subquery)
        ),
        username__iexact=username
    )
    
    # verificar se o usuario logado é o dono do perfil
    is_owner = user_logado == perfil_user
    
    # As contagens já vieram na query
    profile_follow_data = {
        'seguindo': perfil_user.following_count,
        'seguidores': perfil_user.follows_count,
    }

    is_following = perfil_user.is_following

    # --- Posts do perfil ---
    posts = Post.objects.select_related('author').filter(
        author=perfil_user
    ).order_by('-created_at')

    # IDs dos posts que o viewer curtiu (para renderizar coração preenchido)
    liked_post_ids = set(
        Like.objects.filter(user=user_logado, post__in=posts).values_list('post_id', flat=True)
    )

    # IDs dos posts salvos pelo viewer
    bookmarked_post_ids = set(
        Bookmark.objects.filter(user=user_logado, post__in=posts).values_list('post_id', flat=True)
    )

    context = {
        'perfil_user': perfil_user,
        'is_owner': is_owner,
        # Contadores para a página de perfil (do perfil_user)
        'num_seguindo': profile_follow_data['seguindo'],
        'num_seguidores': profile_follow_data['seguidores'],
        'is_following': is_following,
        # Posts do perfil
        'posts': posts,
        'posts_count': posts.count(),
        'liked_post_ids': liked_post_ids,
        'bookmarked_post_ids': bookmarked_post_ids,
    }
    return render(request, 'profile.html', context)

# ----------------------------------------------- ENVIO DE SOLICITAÇÃO DE SEGUIMENTO ----------------------------------------
@login_required(login_url='login')
@require_POST
def send_follow_request(request, username):
    target_user = get_object_or_404(CustomUser, username=username)

    if target_user == request.user:
        return redirect('perfil', username=username)

    if target_user.is_private:
        FollowRequest.objects.get_or_create(
            from_user=request.user,
            to_user=target_user,
            defaults={'status': 'pending'}
        )
    else:
        Follow.objects.get_or_create(
            seguidor=request.user,
            seguindo=target_user
        )

    return redirect('perfil', username=username)

@login_required(login_url='login')
@require_POST
def handler_follow_requests(request, request_id, action):
    """
    O dono da conta privada aceita ou rejeita pedidos de seguir.
    `action` pode ser 'accept' ou 'reject'.
    """
    follow_request = get_object_or_404(
        FollowRequest,
        id = request_id,
        to_user = request.user,
        status = 'pending'
    )

    if action == 'accept':
        follow_request.status = 'accepted'
        follow_request.save()

        Follow.objects.create(
            seguidor = follow_request.from_user,
            seguindo = follow_request.to_user
        )
        
    elif action == 'reject':
        follow_request.status = 'rejected'
        follow_request.save()
    
    return redirect('notification_list')

# ----------------------------------------------- PAGINA DE EDITAR PERFIL ----------------------------------------
@login_required(login_url='login')
def edit_profile(request):
    user = request.user
    
    if request.method == 'POST':
        form = EditUserForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Perfil atualizado com sucesso!')
            return redirect('perfil', username=user.username)
    else:
        form = EditUserForm(instance=user)
    
    context = {
        'form': form,
    }
    return render(request, 'edit_user.html', context)

#--------------------------------------------- PAGINA DE SEGUIDORES ----------------------------------------
@login_required(login_url='login')
def list_following(request, username):
    target_user = get_object_or_404(CustomUser, username=username)
    user_logado = request.user
    
    # Subquery para checar se o user_logado segue o usuário da lista
    is_following_subquery = Follow.objects.filter(
        seguidor=user_logado,
        seguindo=OuterRef('pk')
    )
    
    # Usuários que o target_user segue
    # Buscamos CustomUsers onde a relação 'seguindo' (quem os segue) tem como seguidor o target_user
    users_followed = CustomUser.objects.filter(
        seguindo__seguidor=target_user
    ).annotate(
        is_following=Exists(is_following_subquery)
    ).distinct()

    context = {
        'perfil_user': target_user,
        'seguindo': users_followed,
    }
    
    return render(request, 'following.html', context)

@login_required(login_url='login')
def list_followers(request, username):
    target_user = get_object_or_404(CustomUser, username=username)
    user_logado = request.user
    
    is_following_subquery = Follow.objects.filter(
        seguidor=user_logado,
        seguindo=OuterRef('pk')
    )
    
    # Usuários que seguem o target_user
    # Buscamos CustomUsers onde a relação 'seguidores' (quem eles seguem) tem como seguindo o target_user
    users_followers = CustomUser.objects.filter(
        seguidores__seguindo=target_user
    ).annotate(
        is_following=Exists(is_following_subquery)
    ).distinct()
    
    context = {
        'perfil_user': target_user,
        'seguidores': users_followers,
    }
    
    return render(request, 'followers.html', context)

@login_required(login_url='login')
def notification_list(request):
    notifications = request.user.notifications.select_related(
        'actor',
        'recipient'
    ).order_by('-created_at')[:50]

    NotificationService.mark_all_read(request.user) 

    return render(request, 'notification.html', {
        'notifications': notifications,
    })