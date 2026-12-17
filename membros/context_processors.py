"""Dados da área de membros para o menu lateral e o dashboard."""
from datetime import timedelta

from django.utils import timezone

from . import permissions as perm


def resumo_membros(hoje=None):
    from .models import Membro, Pedido
    hoje = hoje or timezone.localdate()
    aprovados = Membro.objects.filter(estado="aprovado")
    proximos = []
    for m in aprovados.exclude(data_nascimento=None):
        d = m.data_nascimento
        try:
            prox = d.replace(year=hoje.year)
        except ValueError:                       # 29 de Fevereiro
            prox = d.replace(year=hoje.year, day=28)
        if prox < hoje:
            prox = prox.replace(year=hoje.year + 1)
        if (prox - hoje).days <= 7:
            proximos.append((prox, m))
    proximos.sort(key=lambda x: (x[0], x[1].nome.casefold()))
    return {
        "total": Membro.objects.count(),
        "pendentes": Membro.objects.filter(estado="pendente").count(),
        "pedidos_novos": Pedido.objects.filter(estado="pendente").count(),
        "pedidos_em_curso": Pedido.objects.filter(estado="em_curso").count(),
        "aniversarios_semana": [{"membro": m, "data": d, "hoje": d == hoje} for d, m in proximos],
    }


def painel(request):
    """`area_membros` fica disponível em todos os templates (só para quem tem acesso)."""
    u = getattr(request, "user", None)
    if not u or not u.is_authenticated or not perm.e_equipa(u):
        return {"area_membros": None}
    cache_attr = "_area_membros"
    if not hasattr(request, cache_attr):
        setattr(request, cache_attr, resumo_membros())
    return {"area_membros": getattr(request, cache_attr), "membros_admin": perm.e_admin(u)}
