import hashlib
import secrets
from collections import OrderedDict

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_GET, require_POST

from . import permissions as perm
from .celebracoes import (Contexto, celebracoes_do_mes, gerar_calendario, link_email, link_google_calendar,
                          link_whatsapp, mensagem_pastoral, numero_whatsapp, titulo_celebracao)
from .ficha import (IGREJA_PADRAO, MESES, SECOES, data_extenso, extrair_de_texto, formatar_data, iniciais,
                    tempo_desde)
from .forms import IgrejaForm, MembroForm, MembroPublicoForm, PedidoForm
from .models import CalendarioLink, IgrejaLocal, Membro, Pedido


def negar(msg):
    return HttpResponseForbidden(msg)


def _ctx(request, **extra):
    u = request.user
    return {"e_equipa": perm.e_equipa(u), "e_admin": perm.e_admin(u), **extra}


# --------------------------------------------------------------------- lista
@login_required
def lista(request):
    if not perm.pode_ver(request.user):
        return negar("Não tem permissão para consultar fichas de membros.")
    qs = Membro.objects.all()
    termo = request.GET.get("q", "").strip()
    if termo:
        qs = qs.filter(Q(nome__icontains=termo) | Q(ficha_numero__icontains=termo) | Q(telefone__icontains=termo)
                       | Q(whatsapp__icontains=termo) | Q(email__icontains=termo) | Q(morada__icontains=termo))
    situacao = request.GET.get("situacao", "")
    if situacao in dict(Membro.SITUACOES):
        qs = qs.filter(situacao=situacao)
    else:
        situacao = ""
    membros = sorted(qs, key=lambda m: m.nome.casefold())
    grupos = OrderedDict()
    for m in membros:
        m.iniciais = iniciais(m.nome)
        partes = [f"Ficha {m.ficha_numero}" if m.ficha_numero else None, m.contacto,
                  f"Membro há {tempo_desde(m.data_baptismo)}" if m.data_baptismo else
                  (f"Frequenta há {tempo_desde(m.frequenta_desde)}" if m.frequenta_desde else None),
                  f"Nasc. {formatar_data(m.data_nascimento)}" if m.data_nascimento else None]
        m.resumo = " · ".join(p for p in partes if p)
        m.alerta_situacao = m.situacao != "activo"
        grupos.setdefault((m.nome.strip()[:1] or "?").upper(), []).append(m)
    return render(request, "membros/lista.html", _ctx(
        request, grupos=grupos.items(), total=Membro.objects.count(), encontrados=len(membros), termo=termo,
        pendentes=Membro.objects.filter(estado="pendente").count(), pagina="membros",
        situacao=situacao, situacoes=_contagem_situacoes(),
        link_ficha=request.build_absolute_uri(reverse("membros:ficha_publica"))))


def _contagem_situacoes():
    cont = dict(Membro.objects.exclude(estado="rejeitado").values_list("situacao").annotate(n=Count("id")))
    return [{"chave": k, "nome": n, "n": cont.get(k, 0)} for k, n in Membro.SITUACOES]


# ------------------------------------------------------------ criar / editar
@login_required
def criar(request):
    if not perm.pode_criar(request.user):
        return negar("Não tem permissão para registar membros.")
    if request.method == "POST":
        form = MembroForm(request.POST, request.FILES, interno=perm.e_equipa(request.user))
        if form.is_valid():
            obj = form.save(commit=False)
            obj.criado_por = request.user
            if not perm.pode_aprovar(request.user):
                obj.estado = "pendente"
            obj.save()
            messages.success(request, "Ficha de membro registada com sucesso.")
            return redirect("membros:detalhe", pk=obj.pk)
    else:
        form = MembroForm(interno=perm.e_equipa(request.user))
    return render(request, "membros/formulario.html", _ctx(request, form=form, titulo="Nova ficha", pagina="novo"))


@login_required
def editar(request, pk):
    membro = get_object_or_404(Membro, pk=pk)
    if not (perm.pode_gerir(request.user) or membro.criado_por_id == request.user.id):
        return negar("Não tem permissão para editar esta ficha.")
    if request.method == "POST":
        form = MembroForm(request.POST, request.FILES, instance=membro, interno=perm.e_equipa(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Ficha actualizada.")
            return redirect("membros:detalhe", pk=membro.pk)
    else:
        form = MembroForm(instance=membro, interno=perm.e_equipa(request.user))
    return render(request, "membros/formulario.html", _ctx(request, form=form, titulo="Editar ficha", membro=membro))


@login_required
@require_POST
def apagar(request, pk):
    if not perm.e_admin(request.user):
        return negar("Só o administrador pode apagar fichas.")
    membro = get_object_or_404(Membro, pk=pk)
    nome = membro.nome
    membro.delete()
    messages.success(request, f"Ficha de {nome} apagada.")
    return redirect("membros:lista")


@login_required
@require_POST
def aprovar(request, pk):
    if not perm.pode_aprovar(request.user):
        return negar("Só o administrador pode aprovar fichas.")
    membro = get_object_or_404(Membro, pk=pk)
    aprovado = request.POST.get("aprovado", "1") != "0"
    membro.estado = "aprovado" if aprovado else "pendente"
    membro.aprovado_por = request.user if aprovado else None
    membro.aprovado_em = timezone.now() if aprovado else None
    membro.save(update_fields=["estado", "aprovado_por", "aprovado_em", "updated_at"])
    messages.success(request, "Ficha aprovada." if aprovado else "Ficha devolvida a pendente.")
    return redirect(request.POST.get("next") or reverse("membros:detalhe", args=[pk]))


# ------------------------------------------------------------------- detalhe
def _resumo(m):
    j = lambda *p, sep=", ": sep.join(x for x in p if x)
    linhas = [
        ("Nome", m.nome),
        ("Filiação", j(m.filiacao_pai, m.filiacao_mae, sep=" e ")),
        ("Telefone", j(m.telefone, m.telefone2, m.whatsapp, sep=" / ")),
        ("E-mail", m.email),
        ("Morada", j(m.morada, m.rua, m.detalhes_morada)),
        ("Membro desde", f"{formatar_data(m.data_baptismo)} (baptismo) — há {tempo_desde(m.data_baptismo)}" if m.data_baptismo else ""),
        ("Frequenta a igreja", f"desde {formatar_data(m.frequenta_desde)} — há {tempo_desde(m.frequenta_desde)}" if m.frequenta_desde else ""),
    ]
    return [(r, v) for r, v in linhas if v]


@login_required
def detalhe(request, pk):
    membro = get_object_or_404(Membro, pk=pk)
    if not (perm.pode_ver(request.user) or membro.criado_por_id == request.user.id):
        return negar("Não tem permissão para consultar fichas de membros.")
    return render(request, "membros/detalhe.html", _ctx(
        request, membro=membro, resumo=_resumo(membro), pagina="membros",
        pode_gerir=perm.pode_gerir(request.user) or membro.criado_por_id == request.user.id,
        pode_aprovar=perm.pode_aprovar(request.user), data_extenso=data_extenso(membro.data_preenchimento)))


@login_required
def imprimir(request, pk):
    membro = get_object_or_404(Membro, pk=pk)
    if not (perm.pode_ver(request.user) or membro.criado_por_id == request.user.id):
        return negar("Não tem permissão para imprimir fichas de membros.")
    return render(request, "membros/imprimir.html", {"membro": membro, "data_extenso": data_extenso(membro.data_preenchimento)})


@login_required
def word(request, pk):
    membro = get_object_or_404(Membro, pk=pk)
    if not (perm.pode_gerir(request.user) or membro.criado_por_id == request.user.id):
        return negar("Não tem permissão para exportar esta ficha.")
    from .docx_export import construir_documento
    resp = HttpResponse(construir_documento(membro),
                        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    resp["Content-Disposition"] = f'attachment; filename="ficha-{slugify(membro.nome) or membro.pk}.docx"'
    return resp


# -------------------------------------------------------- apoio ao formulário
@login_required
@require_POST
def ler_texto(request):
    """Preencher por texto: devolve os campos reconhecidos em JSON."""
    return JsonResponse({"campos": extrair_de_texto(request.POST.get("texto", ""))})


@login_required
@require_POST
def igreja_nova(request):
    form = IgrejaForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"erro": " ".join(e for l in form.errors.values() for e in l) or "Dados inválidos."}, status=400)
    nome = form.cleaned_data["nome"].strip()
    igreja, criada = IgrejaLocal.objects.get_or_create(nome=nome, defaults={**form.cleaned_data, "nome": nome, "criado_por": request.user})
    return JsonResponse({"nome": igreja.nome, "criada": criada})


# --------------------------------------------------------------- aniversários
def _contexto_igreja(nome, cache):
    chave = (nome or "").lower()
    if chave not in cache:
        i = IgrejaLocal.objects.filter(nome__iexact=nome or "").first()
        cache[chave] = Contexto(igreja=i.nome if i else (nome or IGREJA_PADRAO),
                                pastor=i.pastor if i else "", site=i.site if i else "")
    return cache[chave]


@login_required
def aniversarios(request):
    if not perm.pode_ver(request.user):
        return negar("Não tem permissão para consultar fichas de membros.")
    hoje = timezone.localdate()
    try:
        mes = int(request.GET.get("mes", hoje.month))
    except ValueError:
        mes = hoje.month
    mes = min(max(mes, 1), 12)
    membros = Membro.objects.filter(estado="aprovado")
    nasc, casa = celebracoes_do_mes(membros, mes, hoje.year)
    cache = {}

    def cartao(c):
        ctx = _contexto_igreja(c.membro.igreja_local, cache)
        msg = mensagem_pastoral(c, ctx, hoje.year)
        titulo = titulo_celebracao(c)
        num = numero_whatsapp(c.membro.whatsapp or c.membro.telefone)
        return dict(c=c, ctx=ctx, mensagem=msg, titulo=titulo, iniciais=iniciais(c.membro.nome),
                    whatsapp=link_whatsapp(num, msg), email=link_email(c.membro.email, titulo, msg),
                    calendario=link_google_calendar(c, ctx, hoje.year))

    link = request.session.pop("link_calendario", "")
    return render(request, "membros/aniversarios.html", _ctx(
        request, mes=mes, meses=list(enumerate(MESES, 1)), mes_nome=MESES[mes - 1], pagina="aniversarios",
        nascimentos=[cartao(c) for c in nasc], casamentos=[cartao(c) for c in casa], link_calendario=link))


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


@login_required
@require_POST
def gerar_link_calendario(request):
    if not perm.e_equipa(request.user):
        return negar("Só a equipa pode gerar o link do calendário.")
    CalendarioLink.objects.filter(criado_por=request.user).delete()     # substituir desactiva o anterior
    token = secrets.token_hex(32)
    CalendarioLink.objects.create(token_hash=_hash(token), criado_por=request.user)
    request.session["link_calendario"] = request.build_absolute_uri(reverse("membros:calendario_publico", args=[token]))
    return redirect("membros:aniversarios")


@require_GET
def calendario_publico(request, token):
    import re
    if not re.fullmatch(r"[0-9a-f]{64}", token):
        return HttpResponse("Link inválido", status=401)
    link = CalendarioLink.objects.select_related("criado_por").filter(token_hash=_hash(token)).first()
    if not link or not perm.e_equipa(link.criado_por) or not link.criado_por.is_active:
        return HttpResponse("Link inválido ou revogado", status=401, headers={"Cache-Control": "no-store"})
    resp = HttpResponse(gerar_calendario(Membro.objects.filter(estado="aprovado")), content_type="text/calendar; charset=utf-8")
    resp["Cache-Control"] = "private, no-store"
    resp["Content-Disposition"] = 'inline; filename="aniversarios.ics"'
    resp["Referrer-Policy"] = "no-referrer"
    return resp


# --------------------------------------------------------------------- pedidos
def pedido_publico(request):
    """Página pública do site: qualquer visitante envia um pedido de oração."""
    enviado = request.session.pop("pedido_enviado", False)
    if request.method == "POST":
        ip = request.META.get("REMOTE_ADDR", "?")
        chave = f"pedido-site:{ip}"
        if cache.get(chave, 0) >= 5:
            messages.error(request, "Demasiados pedidos seguidos. Tente novamente dentro de uma hora.")
            form = PedidoForm(request.POST)
        else:
            form = PedidoForm(request.POST)
            if form.is_valid():
                p = form.save(commit=False)
                p.origem = "site"
                p.save()
                cache.set(chave, cache.get(chave, 0) + 1, 3600)
                request.session["pedido_enviado"] = True
                return redirect("membros:pedido_publico")
    else:
        form = PedidoForm()
    return render(request, "membros/pedido_publico.html", {"form": form, "enviado": enviado})


@login_required
def pedidos(request):
    """Caixa de entrada pastoral: pedidos recebidos pelo site."""
    if not perm.e_equipa(request.user):
        return negar("Só a equipa pastoral pode ver os pedidos.")
    todos = Pedido.objects.all()
    filtro = request.GET.get("estado", "pendente")
    if filtro not in dict(Pedido.ESTADOS):
        filtro = "pendente"
    contagens = {v: todos.filter(estado=v).count() for v, _ in Pedido.ESTADOS}
    lista = list(todos.filter(estado=filtro))
    for p in lista:
        p.whatsapp = numero_whatsapp(p.telefone)
        p.link_whatsapp = link_whatsapp(p.whatsapp, f"Graça e paz, {p.nome or 'irmão(ã)'}! Recebemos o seu pedido. ") if p.whatsapp else ""
    return render(request, "membros/pedidos.html", _ctx(
        request, pagina="pedidos", filtro=filtro, total=todos.count(),
        estados=[(v, l, contagens[v]) for v, l in Pedido.ESTADOS], lista=lista))


@login_required
@require_POST
def pedido_estado(request, pk):
    if not perm.e_equipa(request.user):
        return negar("Só a equipa da igreja pode tratar pedidos.")
    p = get_object_or_404(Pedido, pk=pk)
    estado = request.POST.get("estado")
    if estado not in dict(Pedido.ESTADOS):
        raise Http404
    p.estado = estado
    if "resposta" in request.POST:
        p.resposta = request.POST["resposta"].strip()
    p.save()
    messages.success(request, "Pedido actualizado.")
    return redirect(f"{reverse('membros:pedidos')}?estado={estado}")


# --------------------------------------------------------------- administração
@login_required
def administracao(request):
    if not perm.e_equipa(request.user):
        return negar("Apenas a equipa pode ver a administração.")
    User = get_user_model()
    grupos = {n: Group.objects.get_or_create(name=n)[0] for n in (perm.GRUPO_ADMIN, perm.GRUPO_SECRETARIA)}
    utilizadores = []
    if perm.e_admin(request.user):
        for u in User.objects.order_by("username"):
            ids = set(u.groups.values_list("name", flat=True))
            utilizadores.append(dict(u=u, admin=perm.GRUPO_ADMIN in ids or u.is_superuser,
                                     secretaria=perm.GRUPO_SECRETARIA in ids, fixo=u.is_superuser))
    return render(request, "membros/administracao.html", _ctx(
        request, pagina="administracao", utilizadores=utilizadores,
        pendentes=Membro.objects.filter(estado="pendente").order_by("-created_at"),
        pedidos_abertos=Pedido.objects.filter(estado="pendente").count(),
        total=Membro.objects.count()))


@login_required
@require_POST
def definir_papel(request):
    if not perm.e_admin(request.user):
        return negar("Só o administrador pode alterar permissões.")
    User = get_user_model()
    alvo = get_object_or_404(User, pk=request.POST.get("user"))
    nome = {"admin": perm.GRUPO_ADMIN, "secretaria": perm.GRUPO_SECRETARIA}.get(request.POST.get("papel"))
    if not nome:
        raise Http404
    activo = request.POST.get("activo") == "1"
    if not activo and alvo.pk == request.user.pk and nome == perm.GRUPO_ADMIN:
        messages.error(request, "Não podes remover o teu próprio acesso de administrador.")
        return redirect("membros:administracao")
    grupo, _ = Group.objects.get_or_create(name=nome)
    (alvo.groups.add if activo else alvo.groups.remove)(grupo)
    messages.success(request, "Acesso actualizado.")
    return redirect("membros:administracao")


# ------------------------------------------------------ estatísticas (equipa)
@login_required
def estatisticas(request):
    if not perm.e_equipa(request.user):
        return negar("Só a equipa de secretaria e a administração vêem as estatísticas.")
    from .estatisticas import construir
    return render(request, "membros/estatisticas.html", _ctx(request, e=construir(), pagina="estatisticas"))


@login_required
@require_POST
def definir_situacao(request, pk):
    """Altera depressa a situação do membro (activo / inactivo / disciplina / outros motivos)."""
    if not perm.e_equipa(request.user):
        return negar("Só a equipa de secretaria e a administração alteram a situação.")
    membro = get_object_or_404(Membro, pk=pk)
    nova = request.POST.get("situacao", "")
    if nova not in dict(Membro.SITUACOES):
        return redirect("membros:detalhe", pk=pk)
    membro.situacao = nova
    membro.situacao_motivo = request.POST.get("motivo", "").strip()[:255]
    membro.situacao_desde = timezone.localdate() if nova != "activo" else None
    membro.save(update_fields=["situacao", "situacao_motivo", "situacao_desde", "updated_at"])
    messages.success(request, "Situação actualizada.")
    return redirect("membros:detalhe", pk=pk)


# ---------------------------------------------- ficha preenchida pelo membro
def ficha_publica(request):
    """Link externo (no site): o próprio membro preenche a sua ficha; fica por aprovar."""
    enviado = request.session.pop("ficha_enviada", False)
    if request.method == "POST":
        ip = request.META.get("REMOTE_ADDR", "?")
        chave = f"ficha-site:{ip}"
        form = MembroPublicoForm(request.POST, request.FILES)
        if cache.get(chave, 0) >= 5:
            messages.error(request, "Demasiadas fichas enviadas deste dispositivo. Tente novamente dentro de uma hora.")
        elif form.is_valid():
            m = form.save(commit=False)
            m.estado, m.origem, m.criado_por = "pendente", "site", None
            if not m.data_preenchimento:
                m.data_preenchimento = timezone.localdate()
            m.save()
            cache.set(chave, cache.get(chave, 0) + 1, 3600)
            request.session["ficha_enviada"] = True
            return redirect("membros:ficha_publica")
    else:
        form = MembroPublicoForm()
    return render(request, "membros/ficha_publica.html", {"form": form, "enviado": enviado})
