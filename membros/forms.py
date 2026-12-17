from django import forms

from .ficha import IGREJA_PADRAO, IGREJAS_PADRAO, PROGRAMAS, SECOES, TODOS_CAMPOS
from .models import IgrejaLocal, Membro, Pedido

CAMPOS_DATA = [f["name"] for f in TODOS_CAMPOS if f["type"] == "date"]


def nomes_igrejas(atual=""):
    nomes = set(IGREJAS_PADRAO) | set(IgrejaLocal.objects.values_list("nome", flat=True))
    if atual and atual.strip():
        nomes.add(atual)
    return sorted(nomes, key=str.casefold)


class MembroForm(forms.ModelForm):
    programas = forms.MultipleChoiceField(
        label="Programas da igreja que tem assistido",
        choices=[(p, p) for p in PROGRAMAS], required=False, widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = Membro
        fields = [f["name"] for f in TODOS_CAMPOS] + ["foto", "situacao", "situacao_motivo", "situacao_desde"]

    CAMPOS_INTERNOS = ["situacao", "situacao_motivo", "situacao_desde"]

    def __init__(self, *args, interno=True, **kwargs):
        """interno=False retira os campos de uso exclusivo da equipa (situação do membro)."""
        super().__init__(*args, **kwargs)
        if not interno:
            for nome in self.CAMPOS_INTERNOS:
                self.fields.pop(nome, None)
        else:
            self.fields["situacao"].required = False
            self.fields["situacao"].widget.attrs["class"] = "form-select"
            self.fields["situacao_motivo"].widget.attrs.update({"class": "form-control", "placeholder": "Ex.: mudou de cidade, doença, processo disciplinar em curso…"})
            self.fields["situacao_desde"].widget = forms.DateInput(attrs={"type": "date", "class": "form-control"}, format="%Y-%m-%d")
            self.fields["situacao_desde"].input_formats = ["%Y-%m-%d", "%d/%m/%Y"]
        for campo in TODOS_CAMPOS:
            nome, tipo = campo["name"], campo["type"]
            if nome == "programas":
                continue
            f = self.fields[nome]
            f.label = campo["label"]
            attrs = {"class": "form-control", "placeholder": campo["placeholder"]} if campo["placeholder"] else {"class": "form-control"}
            if tipo == "date":
                f.widget = forms.DateInput(attrs={"type": "date", "class": "form-control"}, format="%Y-%m-%d")
                f.input_formats = ["%Y-%m-%d", "%d/%m/%Y"]
            elif tipo == "textarea":
                f.widget = forms.Textarea(attrs={**attrs, "rows": 3})
            elif tipo == "tel":
                f.widget = forms.TextInput(attrs={**attrs, "type": "tel"})
            elif tipo == "select":
                self.fields[nome] = forms.ChoiceField(
                    label=campo["label"], required=False,
                    choices=[("", "—")] + [(o, o) for o in campo["options"]] + self._extra(nome, campo["options"]),
                    widget=forms.Select(attrs={"class": "form-select"}),
                )
            elif tipo == "radio":
                self.fields[nome] = forms.ChoiceField(
                    label=campo["label"], required=False,
                    choices=[(o, o) for o in campo["options"]], widget=forms.RadioSelect,
                )
            elif tipo == "igreja":
                atual = (self.instance.igreja_local if self.instance.pk else "") or IGREJA_PADRAO
                self.fields[nome] = forms.CharField(
                    label=campo["label"], required=False,
                    widget=forms.Select(choices=[("", "—")] + [(n, n) for n in nomes_igrejas(atual)], attrs={"class": "form-select"}),
                )
            else:
                f.widget.attrs.update(attrs)
        self.fields["programas"].widget.attrs["class"] = "form-check-input"
        self.fields["foto"].widget = forms.ClearableFileInput(attrs={"accept": "image/*", "class": "form-control"})
        self.fields["foto"].label = "Fotografia"
        if not self.instance.pk:
            self.initial.setdefault("igreja_local", IGREJA_PADRAO)

    def clean_situacao(self):
        return self.cleaned_data.get("situacao") or (self.instance.situacao if self.instance.pk else "") or "activo"

    def _extra(self, nome, opcoes):
        """Mantém visível um valor antigo que já não esteja nas opções."""
        valor = getattr(self.instance, nome, "") if self.instance.pk else ""
        return [(valor, valor)] if valor and valor not in opcoes else []

    def clean_programas(self):
        return list(self.cleaned_data.get("programas") or [])

    def secoes(self):
        """Secções com os campos já ligados ao formulário, na ordem da ficha."""
        saida = []
        for s in SECOES:
            saida.append({
                "num": s["num"], "title": s["title"],
                "campos": [{"def": c, "bf": self[c["name"]]} for c in s["fields"]],
            })
        return saida


class IgrejaForm(forms.ModelForm):
    class Meta:
        model = IgrejaLocal
        fields = ["nome", "pastor", "whatsapp", "email", "site"]


class PedidoForm(forms.ModelForm):
    """Formulário público do site (pedido de oração, preocupação ou mensagem)."""
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}))  # armadilha anti-spam

    class Meta:
        model = Pedido
        fields = ["tipo", "nome", "telefone", "email", "assunto", "mensagem"]
        widgets = {"mensagem": forms.Textarea(attrs={"rows": 5, "placeholder": "Escreva aqui o seu pedido…"})}
        labels = {"tipo": "Tipo de pedido", "nome": "O seu nome", "telefone": "Telefone / WhatsApp",
                  "email": "E-mail (opcional)", "assunto": "Assunto (opcional)", "mensagem": "Mensagem"}

    def clean_mensagem(self):
        m = self.cleaned_data["mensagem"].strip()
        if len(m) < 5:
            raise forms.ValidationError("Escreva a sua mensagem.")
        return m

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("Pedido inválido.")
        return ""


class MembroPublicoForm(MembroForm):
    """Ficha preenchida pelo próprio membro, através do site (fica por aprovar)."""
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}))  # armadilha anti-spam

    def __init__(self, *args, **kwargs):
        kwargs["interno"] = False
        super().__init__(*args, **kwargs)
        self.fields["nome"].required = True
        self.fields["ficha_numero"].widget = forms.HiddenInput()  # a numeração é atribuída pela secretaria

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("Pedido inválido.")
        return ""

    def clean_foto(self):
        f = self.cleaned_data.get("foto")
        if f and hasattr(f, "size") and f.size > 5 * 1024 * 1024:
            raise forms.ValidationError("A fotografia não pode ter mais de 5 MB.")
        return f

    def clean(self):
        dados = super().clean()
        if not (dados.get("telefone") or dados.get("whatsapp")):
            self.add_error("telefone", "Indique um telefone ou WhatsApp para contacto.")
        return dados
