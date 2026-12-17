from django.contrib import admin

from .ficha import SECOES
from .models import IgrejaLocal, Membro, Pedido


@admin.register(Membro)
class MembroAdmin(admin.ModelAdmin):
    list_display = ("nome", "ficha_numero", "igreja_local", "telefone", "estado", "created_at")
    list_filter = ("estado", "igreja_local", "genero")
    search_fields = ("nome", "ficha_numero", "telefone", "whatsapp", "email", "numero_bi")
    readonly_fields = ("criado_por", "aprovado_por", "aprovado_em", "created_at", "updated_at")
    actions = ["aprovar_fichas"]
    fieldsets = tuple(
        [(f"{s['num']} — {s['title']}", {"fields": tuple(f["name"] for f in s["fields"]) + (("foto",) if s["num"] == "PARTE I" else ())})
         for s in SECOES]
        + [("Registo", {"fields": ("estado", "criado_por", "aprovado_por", "aprovado_em", "created_at", "updated_at")})]
    )

    @admin.action(description="Aprovar fichas seleccionadas")
    def aprovar_fichas(self, request, qs):
        from django.utils import timezone
        qs.update(estado="aprovado", aprovado_por=request.user, aprovado_em=timezone.now())


@admin.register(IgrejaLocal)
class IgrejaLocalAdmin(admin.ModelAdmin):
    list_display = ("nome", "pastor", "whatsapp", "email")
    search_fields = ("nome", "pastor")


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ("tipo", "assunto", "nome", "estado", "created_at")
    list_filter = ("estado", "tipo")
