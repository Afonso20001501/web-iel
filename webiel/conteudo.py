"""Gestão do conteúdo público do site a partir do painel:
notícias (hub), actividades dos departamentos e transmissão em direto."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import DEPARTAMENTOS, TransmissaoForm, form_actividade
from .models import Noticia, Transmissao


def _departamento(chave):
    try:
        return DEPARTAMENTOS[chave]
    except KeyError:
        raise Http404('Departamento desconhecido')


@login_required
def conteudo(request):
    """Página inicial da gestão do site: notícias, actividades e transmissão."""
    deps = []
    for chave, (nome, modelo, icone) in DEPARTAMENTOS.items():
        deps.append({'chave': chave, 'nome': nome, 'icone': icone, 'total': modelo.objects.count(),
                     'ultima': modelo.objects.order_by('-id').first()})
    return render(request, 'webiel/pages/conteudo.html', {
        'noticias_total': Noticia.objects.count(),
        'noticias_publicadas': Noticia.objects.filter(is_published=True).count(),
        'noticias_recentes': Noticia.objects.order_by('-id')[:5],
        'departamentos': deps,
        'transmissao': Transmissao.em_destaque(),
    })


@login_required
def transmissao(request):
    """Formulário do link do YouTube + histórico de transmissões."""
    form = TransmissaoForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        if obj.activo:  # só uma transmissão em destaque de cada vez
            Transmissao.objects.exclude(pk=obj.pk).update(activo=False)
        messages.success(request, 'Transmissão guardada. Já aparece na secção "Cultos Online" do site.' if obj.activo
                         else 'Transmissão guardada (oculta no site).')
        return redirect('webiel:transmissao')
    return render(request, 'webiel/pages/transmissao.html', {
        'form': form, 'atual': Transmissao.em_destaque(),
        'historico': Transmissao.objects.all()[:20],
    })


@login_required
@require_POST
def transmissao_acao(request, pk, acao):
    t = get_object_or_404(Transmissao, pk=pk)
    if acao == 'mostrar':
        Transmissao.objects.exclude(pk=t.pk).update(activo=False)
        t.activo = True
        t.save(update_fields=['activo', 'updated_at'])
        messages.success(request, 'Esta transmissão passou a aparecer no site.')
    elif acao == 'ocultar':
        t.activo = False
        t.save(update_fields=['activo', 'updated_at'])
        messages.success(request, 'Transmissão ocultada do site.')
    elif acao == 'apagar':
        t.delete()
        messages.success(request, 'Transmissão apagada.')
    else:
        raise Http404
    return redirect('webiel:transmissao')


@login_required
def actividades(request, dep, pk=None):
    """Lista + formulário (criar/editar) das actividades de um departamento."""
    nome, modelo, icone = _departamento(dep)
    instancia = get_object_or_404(modelo, pk=pk) if pk else None
    Form = form_actividade(modelo)
    form = Form(request.POST or None, instance=instancia)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Actividade %s. Já aparece na página do departamento.' % ('actualizada' if instancia else 'publicada'))
        return redirect('webiel:actividades', dep=dep)
    return render(request, 'webiel/pages/actividades.html', {
        'dep': dep, 'dep_nome': nome, 'form': form, 'editando': instancia,
        'itens': modelo.objects.order_by('-dataAtividade', '-id'),
        'departamentos': [(k, v[0], v[2]) for k, v in DEPARTAMENTOS.items()],
    })


@login_required
@require_POST
def actividade_apagar(request, dep, pk):
    nome, modelo, _ = _departamento(dep)
    get_object_or_404(modelo, pk=pk).delete()
    messages.success(request, 'Actividade apagada.')
    return redirect('webiel:actividades', dep=dep)
