"""Indicadores do painel de gestão (tudo calculado no servidor, sem dependências externas)."""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from .models import (BancoDeAlimentacao, Carta, CartaRecebida, Casamento, DedicacaoCrianca, Inscricao, Mensagem, Newsletter,
                     Noticia, Prestacao)

DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro",
         "Novembro", "Dezembro"]
MESES_CURTOS = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def data_extenso(d):
    return f"{DIAS[d.weekday()]}, {d.day} de {MESES[d.month - 1]} de {d.year}"


def barras(pares, total=None):
    """[(rótulo, n)] -> linhas com percentagem, para gráficos de barras em CSS."""
    pares = [(r or "Não indicado", n) for r, n in pares if n]
    total = total or sum(n for _, n in pares) or 1
    maximo = max((n for _, n in pares), default=1)
    return [{"rotulo": r, "n": n, "pct": round(100 * n / total), "larg": round(100 * n / maximo)} for r, n in pares]


def colunas_por_mes(qs, campo, meses=6, hoje=None):
    """Contagem por mês dos últimos `meses` meses (inclui meses a zero)."""
    hoje = hoje or timezone.localdate()
    ano, mes = hoje.year, hoje.month
    chaves = []
    for _ in range(meses):
        chaves.append((ano, mes))
        mes -= 1
        if mes == 0:
            ano, mes = ano - 1, 12
    chaves.reverse()
    ini = hoje.replace(year=chaves[0][0], month=chaves[0][1], day=1)
    cont = {(d.year, d.month): n for d, n in
            qs.filter(**{f"{campo}__date__gte": ini}).annotate(m=TruncMonth(campo)).values_list("m").annotate(n=Count("id"))}
    maximo = max(cont.values(), default=1)
    return [{"rotulo": MESES_CURTOS[m - 1], "n": cont.get((a, m), 0), "altura": round(100 * cont.get((a, m), 0) / maximo)}
            for a, m in chaves]


def situacao_cartas(agora, cartas_pend, hoje):
    """Situação das cartas: pendentes vs concluídas, evolução mensal, tipos e tempo de resposta."""
    from membros.estatisticas import _anel
    total = Carta.objects.count()
    feitas = Carta.objects.filter(foi_feita=True).count()
    pend = total - feitas
    anel, legenda = _anel([{"rotulo": "Pendentes", "n": pend}, {"rotulo": "Concluídas", "n": feitas}], cores=["#b5434c", "#4f8a5b"])
    # tempo médio de resposta (últimas 200 cartas concluídas)
    dias = [(c - s).total_seconds() / 86400 for s, c in
            Carta.objects.filter(foi_feita=True, data_conclusao__isnull=False, data_solicitacao__isnull=False)
            .order_by("-data_conclusao").values_list("data_solicitacao", "data_conclusao")[:200] if c >= s]
    # evolução: pedidas vs concluídas por mês (6 meses)
    pedidas = colunas_por_mes(Carta.objects.all(), "data_solicitacao")
    concl = colunas_por_mes(Carta.objects.filter(foi_feita=True), "data_conclusao")
    maximo = max([p["n"] for p in pedidas] + [c["n"] for c in concl] + [1])
    evolucao = [{"rotulo": p["rotulo"], "pedidas": p["n"], "feitas": c["n"],
                 "h1": round(100 * p["n"] / maximo), "h2": round(100 * c["n"] / maximo)} for p, c in zip(pedidas, concl)]
    # situação por tipo de carta
    tipos = {}
    for tipo, feita in Carta.objects.values_list("tipo_carta", "foi_feita"):
        t = tipos.setdefault((tipo or "Não indicado").strip() or "Não indicado", [0, 0])
        t[1 if feita else 0] += 1
    por_tipo = sorted(({"tipo": k, "pend": v[0], "feitas": v[1], "total": v[0] + v[1]} for k, v in tipos.items()),
                      key=lambda x: (-x["pend"], -x["total"]))
    return {
        "cartas_total": total, "taxa_conclusao": round(100 * feitas / total) if total else 0,
        "cartas_atrasadas": cartas_pend.filter(data_solicitacao__lt=agora - timedelta(days=7)).count(),
        "tempo_medio_dias": round(sum(dias) / len(dias), 1) if dias else None,
        "evolucao_max": maximo, "anel_cartas": anel, "legenda_cartas": legenda, "evolucao_cartas": evolucao, "situacao_por_tipo": por_tipo,
    }


def construir_painel(user, hoje=None):
    from membros import permissions as perm
    hoje = hoje or timezone.localdate()
    agora = timezone.now()
    h7, h30 = agora - timedelta(days=7), agora - timedelta(days=30)
    ctx = {"hoje_extenso": data_extenso(hoje)}

    # ---- Secretaria -------------------------------------------------------
    cartas_pend = Carta.objects.filter(foi_feita=False)
    ctx["secretaria"] = {
        "cartas_pendentes": cartas_pend.count(),
        "cartas_feitas": Carta.objects.filter(foi_feita=True).count(),
        "cartas_feitas_30d": Carta.objects.filter(foi_feita=True, data_conclusao__gte=h30).count(),
        "cartas_recebidas": CartaRecebida.objects.count(),
        "nubentes": Casamento.objects.count(),
        "por_tipo": barras(cartas_pend.values_list("tipo_carta").annotate(n=Count("id")).order_by("-n")),
        "ultimas": list(cartas_pend.order_by("-data_solicitacao")[:5]),
        "dedicacoes_novas": DedicacaoCrianca.objects.filter(estado="pendente").count(),
        "dedicacoes_total": DedicacaoCrianca.objects.count(),
    }
    ctx["secretaria"].update(situacao_cartas(agora, cartas_pend, hoje))

    # ---- Actividades e finanças -------------------------------------------
    insc = Inscricao.objects.all()
    arrecadado = insc.filter(pago=True).aggregate(t=Sum("total"))["t"] or Decimal("0")
    arrecadado += Prestacao.objects.filter(pago=True, inscricao__pago=False).aggregate(t=Sum("valor"))["t"] or Decimal("0")
    ctx["actividades"] = {
        "inscricoes": insc.count(),
        "pagas": insc.filter(pago=True).count(),
        "por_pagar": insc.filter(pago=False).count(),
        "novas_30d": insc.filter(data_criacao__gte=h30).count(),
        "arrecadado": arrecadado,
        "por_actividade": barras(insc.values_list("atividade__nome").annotate(n=Count("id")).order_by("-n")[:6]),
        "ultimas": list(insc.select_related("atividade").order_by("-data_criacao")[:5]),
        "banco": BancoDeAlimentacao.objects.count(),
        "banco_30d": BancoDeAlimentacao.objects.filter(created_at__gte=h30).count(),
    }

    # ---- Site e comunicação -----------------------------------------------
    ctx["site"] = {
        "mensagens": Mensagem.objects.count(),
        "mensagens_7d": Mensagem.objects.filter(created_at__gte=h7).count(),
        "newsletter": Newsletter.objects.count(),
        "publicacoes": Noticia.objects.filter(is_published=True).count(),
        "rascunhos": Noticia.objects.filter(is_published=False).count(),
        "ultimas_mensagens": list(Mensagem.objects.order_by("-created_at")[:5]),
    }

    # ---- Membros (só equipa) ----------------------------------------------
    ctx["membros"] = None
    if perm.e_equipa(user):
        from membros.context_processors import resumo_membros
        from membros.models import Membro, Pedido
        base = resumo_membros(hoje)
        todos = Membro.objects.all()
        aprovados = todos.filter(estado="aprovado")
        base.update({
            "aprovados": aprovados.count(),
            "novos_30d": todos.filter(created_at__gte=h30).count(),
            "por_genero": barras(aprovados.values_list("genero").annotate(n=Count("id")).order_by("-n")),
            "por_estado_civil": barras(aprovados.values_list("estado_civil").annotate(n=Count("id")).order_by("-n")),
            "por_mes": colunas_por_mes(todos, "created_at"),
            "ultimos_pedidos": list(Pedido.objects.order_by("-created_at")[:5]),
            "ultimas_fichas": list(todos.order_by("-created_at")[:5]),
        })
        ctx["membros"] = base

    # ---- Fila de atenção ----------------------------------------------------
    fila = []
    def item(n, texto, url, icone, urgente=True):
        if n:
            fila.append({"n": n, "texto": texto, "url": url, "icone": icone, "urgente": urgente})
    from django.urls import reverse
    item(ctx["secretaria"]["cartas_pendentes"], "cartas por elaborar", reverse("webiel:cartas_pendentes"), "bi-envelope-paper")
    item(ctx["secretaria"]["cartas_atrasadas"], "cartas pendentes há mais de 7 dias", reverse("webiel:cartas_pendentes"), "bi-hourglass-split")
    item(ctx["secretaria"]["dedicacoes_novas"], "inscrições de dedicação de crianças por confirmar", reverse("webiel:dedicacoes"), "bi-balloon-heart")
    item(ctx["actividades"]["por_pagar"], "inscrições com pagamento em aberto", reverse("webiel:inscricoes"), "bi-cash-coin", False)
    item(ctx["site"]["mensagens_7d"], "mensagens do site nos últimos 7 dias", reverse("webiel:mensagens_newsletter"), "bi-chat-dots", False)
    if ctx["membros"]:
        m = ctx["membros"]
        item(m["pedidos_novos"], "pedidos de oração por tratar", reverse("membros:pedidos"), "bi-heart")
        item(m["pendentes"], "fichas de membros por aprovar", reverse("membros:administracao"), "bi-person-check")
        item(len([a for a in m["aniversarios_semana"] if a["hoje"]]), "aniversariantes hoje", reverse("membros:aniversarios"), "bi-cake2", False)
    ctx["fila_atencao"] = fila
    return ctx
