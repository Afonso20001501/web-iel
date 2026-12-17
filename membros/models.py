from django.conf import settings
from django.db import models

class Membro(models.Model):
    ESTADOS = [("pendente", "Pendente"), ("aprovado", "Aprovado"), ("rejeitado", "Rejeitado")]
    SITUACOES = [("activo", "Activo"), ("inactivo", "Inactivo"), ("disciplina", "Sob disciplina"),
                 ("outros", "Inactivo por outros motivos")]
    ORIGENS = [("interno", "Registada pela equipa"), ("site", "Preenchida pelo membro (site)")]
    ficha_numero = models.CharField("Ficha Nº", max_length=40, blank=True, db_index=True)
    igreja_local = models.CharField("Igreja local", max_length=255, blank=True, default="Igreja Evangélica do Lubango", db_index=True)
    nome = models.CharField("Nome completo", max_length=255, db_index=True)
    genero = models.CharField("Género", max_length=30, blank=True)
    estado_civil = models.CharField("Estado civil", max_length=50, blank=True)
    conjuge = models.CharField("Cônjuge", max_length=255, blank=True)
    data_matrimonio = models.DateField("Data do matrimónio", null=True, blank=True)
    filiacao_pai = models.CharField("Filiação — pai", max_length=255, blank=True)
    filiacao_mae = models.CharField("Filiação — mãe", max_length=255, blank=True)
    profissao = models.CharField("Profissão", max_length=255, blank=True)
    situacao_profissional = models.CharField("Situação profissional actual", max_length=255, blank=True)
    local_trabalho = models.CharField("Local de trabalho", max_length=255, blank=True)
    escolaridade = models.CharField("Nível de escolaridade", max_length=255, blank=True)
    email = models.EmailField("E-mail", blank=True)
    whatsapp = models.CharField("WhatsApp", max_length=60, blank=True)
    facebook = models.CharField(max_length=255, blank=True)
    instagram = models.CharField(max_length=255, blank=True)
    agregado_familiar = models.CharField(max_length=60, blank=True)
    quantas_criancas = models.CharField("Quantas crianças", max_length=60, blank=True)
    com_quem_vive = models.CharField(max_length=255, blank=True)
    data_nascimento = models.DateField(null=True, blank=True, db_index=True)
    local_nascimento = models.CharField(max_length=255, blank=True)
    data_baptismo = models.DateField(null=True, blank=True)
    local_baptismo = models.CharField(max_length=255, blank=True)
    igreja_baptismo = models.CharField(max_length=255, blank=True)
    apresentou_documento = models.CharField(max_length=20, blank=True)
    morada = models.CharField(max_length=255, blank=True)
    rua = models.CharField(max_length=255, blank=True)
    telefone = models.CharField(max_length=60, blank=True)
    telefone2 = models.CharField(max_length=60, blank=True)
    detalhes_morada = models.TextField(blank=True)
    numero_bi = models.CharField("Nº do Bilhete de Identidade", max_length=80, blank=True)
    frequenta_desde = models.DateField(null=True, blank=True)
    atividade_igreja = models.TextField(blank=True)
    curso_biblico = models.CharField(max_length=20, blank=True)
    curso_biblico_qual = models.CharField(max_length=255, blank=True)
    gostaria_fazer = models.TextField(blank=True)
    dizimista = models.CharField(max_length=20, blank=True)
    conjuge_estado = models.CharField(max_length=100, blank=True)
    conjuge_frequenta = models.CharField(max_length=20, blank=True)
    cultos_domesticos = models.CharField(max_length=20, blank=True)
    dias_horas = models.CharField(max_length=255, blank=True)
    participantes = models.CharField(max_length=255, blank=True)
    programas = models.JSONField(default=list, blank=True)
    pontual = models.CharField(max_length=20, blank=True)
    programas_nao_participa = models.TextField(blank=True)
    motivos = models.CharField(max_length=255, blank=True)
    outros_meios = models.TextField(blank=True)
    gostaria_visitas = models.CharField(max_length=20, blank=True)
    observacoes = models.TextField(blank=True)
    local_preenchimento = models.CharField(max_length=255, blank=True)
    data_preenchimento = models.DateField(null=True, blank=True)
    foto = models.ImageField(upload_to="membros/fotos/", blank=True, null=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default="aprovado", db_index=True)
    # situação do membro na igreja (uso interno da equipa)
    situacao = models.CharField("Situação", max_length=20, choices=SITUACOES, default="activo", db_index=True)
    situacao_motivo = models.CharField("Motivo / observação", max_length=255, blank=True,
                                       help_text="Ex.: mudou de cidade, doença, processo disciplinar em curso…")
    situacao_desde = models.DateField("Desde", null=True, blank=True)
    origem = models.CharField(max_length=10, choices=ORIGENS, default="interno", db_index=True)
    criado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="fichas_membros_criadas")
    aprovado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="fichas_membros_aprovadas")
    aprovado_em = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "Membro"
        verbose_name_plural = "Membros"
        permissions = [("aprovar_membro", "Pode aprovar fichas de membros")]

    def __str__(self):
        return self.nome

    @property
    def contacto(self):
        return self.telefone or self.whatsapp

    @property
    def programas_texto(self):
        return ", ".join(self.programas or [])

    @property
    def pendente(self):
        return self.estado == "pendente"

    @property
    def situacao_curta(self):
        return {"activo": "Activo", "inactivo": "Inactivo", "disciplina": "Disciplina", "outros": "Outros motivos"}[self.situacao]


class IgrejaLocal(models.Model):
    nome = models.CharField(max_length=255, unique=True)
    pastor = models.CharField(max_length=255, blank=True)
    whatsapp = models.CharField(max_length=60, blank=True)
    email = models.EmailField(blank=True)
    site = models.URLField(blank=True)
    criado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["nome"]
        verbose_name = "Igreja local"
        verbose_name_plural = "Igrejas locais"
    def __str__(self): return self.nome


class Pedido(models.Model):
    TIPOS = [("oracao", "Pedido de oração"), ("preocupacao", "Preocupação"), ("mensagem", "Mensagem para a igreja")]
    ESTADOS = [("pendente", "Pedidos não tratados"), ("em_curso", "Pedidos em curso de tratamento"), ("tratado", "Pedidos já atendidos")]
    criado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="pedidos_igreja")
    ORIGENS = [("site", "Site"), ("interno", "Interno")]
    nome = models.CharField(max_length=255, blank=True)
    telefone = models.CharField(max_length=60, blank=True)
    email = models.EmailField(blank=True)
    origem = models.CharField(max_length=10, choices=ORIGENS, default="site", db_index=True)
    tipo = models.CharField(max_length=20, choices=TIPOS, default="oracao")
    assunto = models.CharField(max_length=255, blank=True)
    mensagem = models.TextField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default="pendente", db_index=True)
    resposta = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"

    def __str__(self):
        return f"{self.get_tipo_display()} — {self.assunto or self.nome or self.pk}"

    @property
    def novo(self):
        return self.estado == "pendente"


class CalendarioLink(models.Model):
    """Link privado de subscrição do calendário (só guarda o hash do token)."""
    token_hash = models.CharField(max_length=64, unique=True)
    criado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="calendarios_igreja")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Link de calendário"
        verbose_name_plural = "Links de calendário"
