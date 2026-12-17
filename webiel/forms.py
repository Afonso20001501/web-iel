from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit
from django import forms
from .models import Casamento, Carta, Mensagem, BancoDeAlimentacao, Newsletter, Noticia, Photo
from django.forms.widgets import FileInput
  
class BancoForm(forms.ModelForm):
    class Meta:
        model = BancoDeAlimentacao
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enviar'))

class NewsForm(forms.ModelForm):
    class Meta:
        model = Newsletter
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enviar'))

class CasaForm(forms.ModelForm):
    class Meta:
        
        model = Casamento
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs) 
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enviar'))

class MensForm(forms.ModelForm):
    class Meta:
        model = Mensagem
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enviar'))

class CartForm(forms.ModelForm):
    class Meta:
        model = Carta
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enviar'))

class NoticiaForm(forms.ModelForm):
    class Meta:
        model = Noticia
        fields = [
            'title', 'category', 'description', 'cover',
            'dataEvento', 'autorCitacao', 'autorCargo', 'citacao', 'is_published'
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Digite o título da publicação',
                'required': 'required'
            }),
            'category': forms.Select(attrs={
                'class': 'form-control',
                'required': 'required'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Digite a descrição da publicação',
                'rows': 5,
                'required': 'required'
            }),
            'cover': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'dataEvento': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex.: 31/12/2025',
            }),
            'autorCitacao': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nome do autor da citação',
            }),
            'autorCargo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Cargo do autor',
            }),
            'citacao': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Digite a citação', 
                'rows': 4,
            }),
            'is_published': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }
        labels = {
            'title': 'Título',
            'category': 'Categoria',
            'description': 'Descrição',
            'cover': 'Imagem de Capa',
            'dataEvento': 'Data do Evento',
            'autorCitacao': 'Autor da Citação',
            'autorCargo': 'Cargo do Autor',
            'citacao': 'Citação',
            'is_published': 'Publicar imediatamente',
        }

class NoticiaForm(forms.ModelForm):
    class Meta:
        model = Noticia
        exclude = ['author', 'slug']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control'}),
            'cover': forms.FileInput(attrs={'class': 'form-control'}),
            'dataEvento': forms.TextInput(attrs={'class': 'form-control'}),
            'autorCitacao': forms.TextInput(attrs={'class': 'form-control'}),
            'autorCargo': forms.TextInput(attrs={'class': 'form-control'}),
            'citacao': forms.Textarea(attrs={'class': 'form-control'}),
            'is_published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
class MultipleFileInput(FileInput):
    def __init__(self, attrs=None):
        super().__init__(attrs)
        self.attrs['multiple'] = 'multiple'

class PhotoAdminForm(forms.ModelForm):
    image = forms.FileField(widget=MultipleFileInput(), label="Imagens (máximo 30)")

    class Meta:
        model = Photo
        fields = ['department', 'image', 'description']


MAX_FOTOS = 5


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    """Aceita várias imagens num só envio (até MAX_FOTOS)."""
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        limpar = super().clean
        if not data:
            return limpar(data, initial)
        ficheiros = data if isinstance(data, (list, tuple)) else [data]
        if len(ficheiros) > MAX_FOTOS:
            raise forms.ValidationError('Pode enviar no máximo %d fotos de cada vez.' % MAX_FOTOS)
        saida = []
        for f in ficheiros:
            if getattr(f, 'size', 0) > 5 * 1024 * 1024:
                raise forms.ValidationError('A imagem %s excede o tamanho máximo de 5 MB.' % f.name)
            saida.append(limpar(f, initial))
        return saida


class PhotoForm(forms.ModelForm):
    image = MultipleImageField(
        label='Imagens', widget=MultipleFileInput(attrs={'class': 'form-control', 'accept': 'image/*', 'multiple': True}),
        help_text='Seleccione até %d fotos de uma só vez.' % MAX_FOTOS)

    class Meta:
        model = Photo
        fields = ['image', 'department', 'description']
        widgets = {
            'department': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Descreva as fotos (opcional)', 'rows': 4}),
        }
        labels = {'department': 'Departamento', 'description': 'Descrição'}

    def save(self, commit=True):
        """Cria uma Photo por imagem seleccionada."""
        criadas = []
        for img in self.cleaned_data['image']:
            criadas.append(Photo.objects.create(image=img, department=self.cleaned_data['department'],
                                                description=self.cleaned_data.get('description')))
        return criadas

# --- Conteúdo do site (painel) ---------------------------------------------
from django import forms as _f
from .youtube import extrair_video_id
from .models import Transmissao, Mocidade, Adolescentes, Devem, Musica, Senhoras, Homens


class TransmissaoForm(_f.ModelForm):
    class Meta:
        model = Transmissao
        fields = ['titulo', 'url', 'activo']
        widgets = {
            'titulo': _f.TextInput(attrs={'placeholder': 'Ex.: Culto de Domingo'}),
            'url': _f.URLInput(attrs={'placeholder': 'https://www.youtube.com/watch?v=...'}),
        }

    def clean_url(self):
        url = self.cleaned_data['url']
        if not extrair_video_id(url):
            raise _f.ValidationError('Link do YouTube inválido. Cole o endereço do vídeo ou da transmissão (watch?v=…, youtu.be/…, /live/…).')
        return url

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.video_id = extrair_video_id(obj.url)
        if commit:
            obj.save()
        return obj


DEPARTAMENTOS = {
    'mocidade': ('Mocidade', Mocidade, 'bi-lightning-charge'),
    'adolescentes': ('Adolescentes', Adolescentes, 'bi-emoji-smile'),
    'devem': ('DEVEM', Devem, 'bi-heart'),
    'senhoras': ('Senhoras', Senhoras, 'bi-flower1'),
    'homens': ('Sociedade de Homens', Homens, 'bi-person-standing'),
    'musica': ('Música', Musica, 'bi-music-note-beamed'),
}


def form_actividade(modelo):
    """ModelForm para as actividades de qualquer departamento."""
    class _Form(_f.ModelForm):
        class Meta:
            model = modelo
            fields = ['atividade', 'dataAtividade', 'horario', 'local', 'presidente', 'descricao']
            labels = {'atividade': 'Actividade', 'dataAtividade': 'Data', 'horario': 'Hora',
                      'local': 'Local', 'presidente': 'Responsável / Presidente', 'descricao': 'Descrição'}
            widgets = {
                'dataAtividade': _f.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
                'horario': _f.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
                'descricao': _f.Textarea(attrs={'rows': 4}),
            }
    return _Form


from .models import DedicacaoCrianca


class DedicacaoForm(_f.ModelForm):
    """Inscrição pública para a Dedicação de Crianças."""
    website = _f.CharField(required=False, widget=_f.TextInput(attrs={'tabindex': '-1', 'autocomplete': 'off'}))  # armadilha anti-spam

    class Meta:
        model = DedicacaoCrianca
        fields = ['nome_crianca', 'data_nascimento', 'genero', 'local_nascimento', 'pai', 'mae', 'responsavel',
                  'telefone', 'email', 'morada', 'pais_membros', 'igreja_origem', 'observacoes']
        widgets = {
            'data_nascimento': _f.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'observacoes': _f.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for n, f in self.fields.items():
            if n == 'website':
                continue
            f.widget.attrs.setdefault('class', 'form-select' if isinstance(f.widget, _f.Select) else 'form-control')
            if n != 'observacoes':
                f.widget.attrs.setdefault('placeholder', f.label)
        self.fields['genero'].choices = [('', 'Género da criança')] + list(DedicacaoCrianca._meta.get_field('genero').choices)
        self.fields['data_nascimento'].input_formats = ['%Y-%m-%d', '%d/%m/%Y']
        self.fields['pai'].required = False
        self.fields['mae'].required = False

    def clean_data_nascimento(self):
        from django.utils import timezone
        d = self.cleaned_data['data_nascimento']
        if d > timezone.localdate():
            raise _f.ValidationError('A data de nascimento não pode estar no futuro.')
        if (timezone.localdate() - d).days > 365 * 13:
            raise _f.ValidationError('A dedicação é para crianças pequenas (até 12 anos).')
        return d

    def clean(self):
        dados = super().clean()
        if not (dados.get('pai') or dados.get('mae')):
            self.add_error('mae', 'Indique pelo menos o nome do pai ou da mãe.')
        return dados

    def clean_website(self):
        if self.cleaned_data.get('website'):
            raise _f.ValidationError('Pedido inválido.')
        return ''
