from django import template
from django.utils.html import format_html

register = template.Library()


@register.simple_tag
def L(valor, largura="auto"):
    """Valor preenchido sobre linha pontilhada, como na ficha em papel."""
    texto = "" if valor is None else str(valor).strip()
    estilo = "" if largura == "auto" else f"min-width:{largura}"
    return format_html('<span class="ficha-line" style="{}">{}</span>', estilo, texto or " ")


@register.simple_tag
def SN(valor):
    return format_html(
        '<span class="sn">Sim <span class="ficha-line">{}</span> Não <span class="ficha-line">{}</span></span>',
        "X" if valor == "Sim" else " ", "X" if valor == "Não" else " ")
