from django.urls import path

from . import views

app_name = "membros"
urlpatterns = [
    path("", views.lista, name="lista"),
    path("novo/", views.criar, name="criar"),
    path("aniversarios/", views.aniversarios, name="aniversarios"),
    path("aniversarios/calendario/gerar/", views.gerar_link_calendario, name="calendario_gerar"),
    path("calendario/<str:token>.ics", views.calendario_publico, name="calendario_publico"),
    path("ficha/", views.ficha_publica, name="ficha_publica"),
    path("estatisticas/", views.estatisticas, name="estatisticas"),
    path("<int:pk>/situacao/", views.definir_situacao, name="definir_situacao"),
    path("pedido-de-oracao/", views.pedido_publico, name="pedido_publico"),
    path("pedidos/", views.pedidos, name="pedidos"),
    path("pedidos/<int:pk>/estado/", views.pedido_estado, name="pedido_estado"),
    path("administracao/", views.administracao, name="administracao"),
    path("administracao/papel/", views.definir_papel, name="definir_papel"),
    path("igrejas/nova/", views.igreja_nova, name="igreja_nova"),
    path("ler-texto/", views.ler_texto, name="ler_texto"),
    path("<int:pk>/", views.detalhe, name="detalhe"),
    path("<int:pk>/editar/", views.editar, name="editar"),
    path("<int:pk>/aprovar/", views.aprovar, name="aprovar"),
    path("<int:pk>/apagar/", views.apagar, name="apagar"),
    path("<int:pk>/imprimir/", views.imprimir, name="imprimir"),
    path("<int:pk>/word/", views.word, name="word"),
]
