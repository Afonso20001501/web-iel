"""Dedicação de Crianças: inscrição pública (site) e gestão no painel."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .forms import DedicacaoForm
from .models import DedicacaoCrianca


def dedicacao_publica(request):
    enviado = request.session.pop('dedicacao_enviada', False)
    if request.method == 'POST':
        chave = 'dedicacao-site:%s' % request.META.get('REMOTE_ADDR', '?')
        form = DedicacaoForm(request.POST)
        if cache.get(chave, 0) >= 5:
            messages.error(request, 'Demasiadas inscrições seguidas. Tente novamente dentro de uma hora.')
        elif form.is_valid():
            form.save()
            cache.set(chave, cache.get(chave, 0) + 1, 3600)
            request.session['dedicacao_enviada'] = True
            return redirect('webiel:dedicacao')
    else:
        form = DedicacaoForm()
    return render(request, 'webiel/pages/dedicacao.html', {'form': form, 'enviado': enviado})


def _whatsapp(tel):
    from membros.celebracoes import numero_whatsapp
    try:
        n = numero_whatsapp(tel)
    except Exception:
        n = ''
    return 'https://wa.me/%s' % n if n else ''


@login_required
def dedicacoes(request):
    estado = request.GET.get('estado', '')
    qs = DedicacaoCrianca.objects.all()
    cont = dict(DedicacaoCrianca.objects.values_list('estado').annotate(n=Count('id')))
    if estado in dict(DedicacaoCrianca.ESTADOS):
        qs = qs.filter(estado=estado)
    else:
        estado = ''
    itens = list(qs)
    for d in itens:
        d.wa = _whatsapp(d.telefone)
    return render(request, 'webiel/pages/dedicacoes.html', {
        'itens': itens, 'estado': estado, 'total': sum(cont.values()),
        'estados': [{'chave': k, 'nome': n, 'n': cont.get(k, 0)} for k, n in DedicacaoCrianca.ESTADOS],
    })


@login_required
@require_POST
def dedicacao_acao(request, pk):
    d = get_object_or_404(DedicacaoCrianca, pk=pk)
    if request.POST.get('apagar'):
        d.delete()
        messages.success(request, 'Inscrição apagada.')
        return redirect('webiel:dedicacoes')
    novo = request.POST.get('estado', d.estado)
    if novo in dict(DedicacaoCrianca.ESTADOS):
        d.estado = novo
    if 'data_cerimonia' in request.POST:
        d.data_cerimonia = parse_date(request.POST['data_cerimonia'] or '') or None
    if 'nota_interna' in request.POST:
        d.nota_interna = request.POST['nota_interna'].strip()[:255]
    d.save()
    messages.success(request, 'Inscrição actualizada.')
    return redirect(request.POST.get('next') or 'webiel:dedicacoes')
