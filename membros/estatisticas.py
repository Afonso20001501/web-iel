"""Estatísticas das fichas de membros (calculadas no servidor; gráficos em CSS)."""
from collections import Counter
from datetime import date

from django.db.models import Count
from django.db.models.functions import TruncMonth

from .models import Membro

MESES_CURTOS = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
# paleta do design (tinta, vinho, ouro, verde, cinza) — usada nos anéis
CORES = ["#3d62a8", "#b5434c", "#b28938", "#4f8a5b", "#8d96a8"]  # visíveis em fundo claro e escuro


def _idade(nasc, hoje):
    return hoje.year - nasc.year - ((hoje.month, hoje.day) < (nasc.month, nasc.day))


def _barras(cont, ordem=None, total=None):
    itens = [(k, cont[k]) for k in (ordem or sorted(cont, key=lambda k: -cont[k])) if cont.get(k)]
    total = total or sum(n for _, n in itens) or 1
    maximo = max((n for _, n in itens), default=1)
    return [{"rotulo": k or "Não indicado", "n": n, "pct": round(100 * n / total), "larg": round(100 * n / maximo)} for k, n in itens]


def _anel(itens, cores=None):
    """itens = [{'rotulo','n'}] -> gradiente cónico CSS + legenda com cor."""
    total = sum(i["n"] for i in itens)
    if not total:
        return "", []
    acum, partes, legenda = 0.0, [], []
    for i, it in enumerate(itens):
        cor = (cores or CORES)[i % len(cores or CORES)]
        ini, acum = acum, acum + 100 * it["n"] / total
        partes.append(f"{cor} {ini:.2f}% {acum:.2f}%")
        legenda.append({**it, "cor": cor, "pct": round(100 * it["n"] / total)})
    return "conic-gradient(" + ", ".join(partes) + ")", legenda


def construir(hoje=None):
    hoje = hoje or date.today()
    todos = Membro.objects.exclude(estado="rejeitado")
    base = todos.filter(estado="aprovado")
    total = base.count()

    # situação (inclui só fichas aprovadas)
    cont_sit = dict(base.values_list("situacao").annotate(n=Count("id")))
    situacoes = [{"chave": k, "rotulo": nome, "n": cont_sit.get(k, 0)} for k, nome in Membro.SITUACOES]
    anel_sit, legenda_sit = _anel([s for s in situacoes if s["n"]])

    # género e estado civil
    genero = Counter((g or "Não indicado") for g in base.values_list("genero", flat=True))
    civil = Counter((c or "Não indicado") for c in base.values_list("estado_civil", flat=True))
    anel_gen, legenda_gen = _anel([{"rotulo": k, "n": n} for k, n in genero.most_common()])

    # idades
    faixas = [("0–17 anos", 0, 17), ("18–29", 18, 29), ("30–44", 30, 44), ("45–59", 45, 59), ("60 ou mais", 60, 200)]
    idades = Counter()
    for nasc in base.exclude(data_nascimento=None).values_list("data_nascimento", flat=True):
        a = _idade(nasc, hoje)
        for nome, lo, hi in faixas:
            if lo <= a <= hi:
                idades[nome] += 1
                break
    sem_data = base.filter(data_nascimento=None).count()
    ordem_idades = [f[0] for f in faixas]

    # novas fichas nos últimos 12 meses
    ano, mes, chaves = hoje.year, hoje.month, []
    for _ in range(12):
        chaves.append((ano, mes))
        mes -= 1
        if mes == 0:
            ano, mes = ano - 1, 12
    chaves.reverse()
    ini = date(chaves[0][0], chaves[0][1], 1)
    por_mes = {(d.year, d.month): n for d, n in
               base.filter(created_at__date__gte=ini).annotate(m=TruncMonth("created_at")).values_list("m").annotate(n=Count("id"))}
    maximo = max(por_mes.values(), default=1)
    meses = [{"rotulo": MESES_CURTOS[m - 1], "n": por_mes.get((a, m), 0), "altura": round(100 * por_mes.get((a, m), 0) / maximo)} for a, m in chaves]

    # percurso na igreja
    baptizados = base.exclude(data_baptismo=None).count()
    sim = lambda campo: sum(1 for v in base.values_list(campo, flat=True) if (v or "").strip().lower().startswith("sim"))
    # nascimentos por mês (para aniversários)
    nasc_mes = Counter(d.month for d in base.exclude(data_nascimento=None).values_list("data_nascimento", flat=True))

    return {
        "total": total,
        "pendentes": todos.filter(estado="pendente").count(),
        "do_site": todos.filter(estado="pendente", origem="site").count(),
        "situacoes": situacoes, "anel_situacao": anel_sit, "legenda_situacao": legenda_sit,
        "inactivos": sum(s["n"] for s in situacoes if s["chave"] != "activo"),
        "genero": _barras(genero), "anel_genero": anel_gen, "legenda_genero": legenda_gen,
        "estado_civil": _barras(civil),
        "idades": _barras(idades, ordem_idades, total=total), "sem_data_nascimento": sem_data,
        "meses": meses, "novos_12m": sum(m["n"] for m in meses),
        "baptizados": baptizados, "nao_baptizados": total - baptizados,
        "dizimistas": sim("dizimista"), "curso_biblico": sim("curso_biblico"), "cultos_domesticos": sim("cultos_domesticos"),
        "nascimentos": [{"rotulo": MESES_CURTOS[m - 1], "n": nasc_mes.get(m, 0),
                         "altura": round(100 * nasc_mes.get(m, 0) / (max(nasc_mes.values()) if nasc_mes else 1))} for m in range(1, 13)],
        "situacoes_detalhe": list(base.exclude(situacao="activo").order_by("situacao", "nome")[:50]),
    }
