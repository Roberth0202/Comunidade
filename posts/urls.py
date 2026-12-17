from django.urls import path
from . import views

urlpatterns = [
    # Feed de posts
    path('', views.feed_view, name='home'),
    # Detalhes do post
    path('<str:username>/post/<int:post_id>/', views.post_detail, name='post_detail'),
    # Curtir/Descurtir post
    path('post/<int:post_id>/like/', views.toggle_like, name='toggle_like'),
    # Salvar/Remover dos salvos
    path('post/<int:post_id>/bookmark/', views.toggle_bookmark, name='toggle_bookmark'),
    # Deletar post
    path('post/<int:post_id>/delete/', views.delete_post, name='delete_post'),
    # Curtir/Descurtir comentário
    path('comment/<int:comment_id>/like/', views.toggle_comment_like, name='toggle_comment_like'),
    # Deletar comentário
    path('comment/<int:comment_id>/delete/', views.delete_comment, name='delete_comment'),
    # Criar comentário (AJAX)
    path('post/<int:post_id>/comment/', views.create_comment, name='create_comment'),
    # Responder comentário (AJAX)
    path('comment/<int:comment_id>/reply/', views.create_reply, name='create_reply'),
    # Carregar respostas de um comentário (AJAX)
    path('comment/<int:comment_id>/replies/', views.load_replies, name='load_replies'),
]