"""Estrutura da ficha de membro (igual à ficha-membros original).

Uma única definição alimenta o formulário, a página de detalhe, a ficha
impressa, o Word e a leitura de texto livre.
"""
import re
import unicodedata
from datetime import date

IGREJA_PADRAO = "Igreja Evangélica do Lubango"

PROGRAMAS = [
    "Culto das 8:00 às 9:30",
    "Culto das 11:00 às 12:30",
    "Escola Bíblica Dominical (10:00–10:50)",
    "Cultos de oração",
    "Encontro da Sociedade de Senhoras",
    "Encontro de Homens",
    "Encontro da Juventude",
    "Encontro de Adolescentes",
]

IGREJAS_PADRAO = [
    IGREJA_PADRAO,
    "Igreja Evangélica da Huíla",
    "Igreja Evangélica do Namibe",
    "Igreja Evangélica de Benguela",
    "Igreja Evangélica de Luanda",
]

SIM_NAO = ["Sim", "Não"]
ESTADOS_CIVIS = ["Solteiro(a)", "Casado(a)", "União de facto", "Divorciado(a)", "Viúvo(a)"]


def F(name, label, tipo="text", full=False, options=None, placeholder=""):
    return dict(name=name, label=label, type=tipo, full=full, options=options or [], placeholder=placeholder)


SECOES = [
    dict(num="PARTE I", title="Identificação", fields=[
        F("ficha_numero", "Ficha Nº", placeholder="Ex.: 021"),
        F("igreja_local", "Igreja Evangélica d…", "igreja"),
        F("nome", "Nome completo", full=True),
        F("genero", "Género", "select", options=["Masculino", "Feminino"]),
        F("estado_civil", "Estado civil", "select", options=ESTADOS_CIVIS),
        F("conjuge", "Cônjuge"),
        F("data_matrimonio", "Data do matrimónio", "date"),
        F("filiacao_pai", "Filiação — pai"),
        F("filiacao_mae", "Filiação — mãe"),
        F("profissao", "Profissão"),
        F("situacao_profissional", "Situação profissional actual"),
        F("local_trabalho", "Local de trabalho", full=True),
        F("escolaridade", "Nível de escolaridade"),
        F("email", "E-mail", "email"),
        F("whatsapp", "Whatsapp", "tel"),
        F("telefone", "Telefone", "tel"),
        F("telefone2", "Telefone alternativo", "tel"),
        F("facebook", "Facebook"),
        F("instagram", "Instagram"),
        F("numero_bi", "Nº do Bilhete de Identidade"),
        F("agregado_familiar", "Nº de agregado familiar"),
        F("quantas_criancas", "Quantas crianças?"),
        F("com_quem_vive", "Com quem vive?", full=True),
        F("data_nascimento", "Data de nascimento", "date"),
        F("local_nascimento", "Local de nascimento"),
        F("data_baptismo", "Data de baptismo", "date"),
        F("local_baptismo", "Local de baptismo"),
        F("igreja_baptismo", "Igreja onde baptizou"),
        F("frequenta_desde", "Frequenta a igreja desde", "date"),
        F("apresentou_documento", "Apresentou documento ou carta de transferência?", "radio", full=True, options=SIM_NAO),
        F("morada", "Morada (bairro/município)"),
        F("rua", "Rua"),
        F("detalhes_morada", "Detalhes da morada", "textarea", full=True),
    ]),
    dict(num="PARTE II", title="Testemunho / Vida Cristã", fields=[
        F("atividade_igreja", "Actividade específica na igreja", "textarea", full=True,
          placeholder="diácono, corista, zelador, professor de EBD, EBC, etc."),
        F("curso_biblico", "Frequentou algum curso bíblico?", "radio", options=SIM_NAO),
        F("curso_biblico_qual", "Qual?"),
        F("gostaria_fazer", "O que gostaria de fazer?", "textarea", full=True,
          placeholder="ensinar, cantar, visitar enfermos, contribuir materialmente, etc."),
        F("dizimista", "É dizimista regular?", "radio", options=SIM_NAO),
        F("conjuge_estado", "O cônjuge é (membro, catecúmeno, ouvinte, ateu)"),
        F("conjuge_frequenta", "O cônjuge frequenta os cultos na igreja?", "radio", options=SIM_NAO),
        F("cultos_domesticos", "Há cultos domésticos no lar?", "radio", options=SIM_NAO),
        F("dias_horas", "Dias e horas da semana"),
        F("participantes", "Participantes", placeholder="pais, mãe, filhos, vizinhos"),
        F("programas", "Programas da igreja que tem assistido", "checkboxes", full=True, options=PROGRAMAS),
        F("pontual", "É pontual?", "radio", options=SIM_NAO),
        F("programas_nao_participa", "Programas que nunca participou ou não participa com regularidade", "textarea", full=True),
        F("motivos", "Motivos", placeholder="falta de interesse, falta de tempo, etc."),
        F("outros_meios", "Outros meios conhecidos para o crescimento espiritual", "textarea", full=True),
        F("gostaria_visitas", "Gostaria de ter visitas de Estudos Bíblicos ou Cultos Domésticos?", "radio", options=SIM_NAO),
        F("observacoes", "Observações", "textarea", full=True),
        F("local_preenchimento", "Local do preenchimento", placeholder="Lubango"),
        F("data_preenchimento", "Data do preenchimento", "date"),
    ]),
]

TODOS_CAMPOS = [f for s in SECOES for f in s["fields"]]
CAMPOS_POR_NOME = {f["name"]: f for f in TODOS_CAMPOS}

MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto",
         "Setembro", "Outubro", "Novembro", "Dezembro"]


def formatar_data(d):
    return d.strftime("%d/%m/%Y") if d else ""


def data_extenso(d):
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}" if d else ""


def tempo_desde(d, hoje=None):
    """Tempo decorrido desde uma data, em anos e meses."""
    if not d:
        return ""
    hoje = hoje or date.today()
    meses = (hoje.year - d.year) * 12 + (hoje.month - d.month)
    if hoje.day < d.day:
        meses -= 1
    if meses < 0:
        return ""
    anos, resto = divmod(meses, 12)
    partes = []
    if anos:
        partes.append(f"{anos} {'ano' if anos == 1 else 'anos'}")
    if resto:
        partes.append(f"{resto} {'mês' if resto == 1 else 'meses'}")
    return " e ".join(partes) if partes else "menos de 1 mês"


def iniciais(nome):
    return "".join(p[0].upper() for p in (nome or "").split()[:2])


# ---------------------------------------------------------------------------
# Normalização de texto livre / documentos
# ---------------------------------------------------------------------------

def sem_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower().strip()


def normalizar_data(valor):
    """Converte datas em vários formatos para AAAA-MM-DD (ou None)."""
    t = valor.strip()
    m = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$", t)
    if m:
        a, mm, d = m.groups()
        return f"{a}-{int(mm):02d}-{int(d):02d}"
    m = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})$", t)
    if m:
        d, mm, a = m.groups()
        if len(a) == 2:
            a = ("19" if int(a) > 30 else "20") + a
        return f"{a}-{int(mm):02d}-{int(d):02d}"
    m = re.match(r"^(\d{1,2})\s*(?:de)?\s*([a-zçãéêó]+)\s*(?:de)?\s*(\d{4})$", t, re.I)
    if m:
        d, mes, a = m.groups()
        for i, nome in enumerate(MESES):
            if sem_acentos(nome) == sem_acentos(mes):
                return f"{a}-{i + 1:02d}-{int(d):02d}"
    return None


def _sim_nao(v):
    t = sem_acentos(v)
    if t in ("sim", "s", "x", "yes", "true", "sim."):
        return "Sim"
    if t in ("nao", "n", "no", "false", "nao."):
        return "Não"
    return None


def _por_opcao(v, opcoes):
    t = sem_acentos(v)
    for o in opcoes:
        if sem_acentos(o) == t:
            return o
    for o in opcoes:
        so = sem_acentos(o)
        if t and (so.startswith(t) or t.startswith(so)):
            return o
    return None


def _programa(v):
    t = sem_acentos(v)
    for p in PROGRAMAS:
        if sem_acentos(p) == t:
            return p
    if "8" in t: return PROGRAMAS[0]
    if "11" in t: return PROGRAMAS[1]
    if "biblica dominical" in t or "ebd" in t or "10" in t: return PROGRAMAS[2]
    if "ora" in t: return PROGRAMAS[3]
    if "senhora" in t: return PROGRAMAS[4]
    if "homen" in t: return PROGRAMAS[5]
    if "juventude" in t or "jovens" in t: return PROGRAMAS[6]
    if "adolescente" in t: return PROGRAMAS[7]
    return None


def normalizar_extraidos(bruto):
    out = {}
    for chave, valor in bruto.items():
        campo = CAMPOS_POR_NOME.get(chave)
        if not campo or valor is None:
            continue
        if campo["type"] == "checkboxes":
            lista = valor if isinstance(valor, list) else re.split(r"[,;]", str(valor))
            norm = []
            for p in lista:
                n = _programa(str(p))
                if n and n not in norm:
                    norm.append(n)
            if norm:
                out[chave] = norm
            continue
        texto = str(valor).strip()
        if not texto or sem_acentos(texto) in ("n/a", "nao consta"):
            continue
        tipo = campo["type"]
        if tipo == "date":
            d = normalizar_data(texto)
            if d:
                out[chave] = d
        elif tipo == "radio":
            r = _sim_nao(texto)
            if r:
                out[chave] = r
        elif tipo == "select":
            if chave == "genero":
                t = sem_acentos(texto)
                o = "Masculino" if t.startswith("m") else "Feminino" if t.startswith("f") else None
            else:
                o = _por_opcao(texto, campo["options"])
            if o:
                out[chave] = o
        elif tipo == "email" and "@" not in texto:
            continue
        else:
            out[chave] = texto
    return out


SINONIMOS = {
    "ficha_numero": ["ficha", "ficha n", "numero da ficha", "n ficha"],
    "igreja_local": ["igreja", "igreja local"],
    "nome": ["nome", "nome completo", "membro"],
    "genero": ["genero", "sexo"],
    "estado_civil": ["estado civil"],
    "conjuge": ["conjuge", "esposa", "esposo", "marido", "mulher"],
    "data_matrimonio": ["data do matrimonio", "matrimonio", "casamento", "data de casamento"],
    "filiacao_pai": ["pai", "filiacao pai", "nome do pai"],
    "filiacao_mae": ["mae", "filiacao mae", "nome da mae"],
    "profissao": ["profissao", "ocupacao"],
    "situacao_profissional": ["situacao profissional", "situacao profissional actual", "situacao"],
    "local_trabalho": ["local de trabalho", "trabalho", "empresa"],
    "escolaridade": ["escolaridade", "nivel de escolaridade", "estudos", "classe"],
    "email": ["email", "e mail", "correio electronico"],
    "whatsapp": ["whatsapp", "whats app", "zap"],
    "telefone": ["telefone", "telemovel", "contacto", "contacto de telefone", "tel"],
    "telefone2": ["telefone alternativo", "telefone 2", "outro telefone", "telefone secundario"],
    "facebook": ["facebook", "fb"],
    "instagram": ["instagram", "ig"],
    "numero_bi": ["bi", "n do bi", "numero do bi", "numero do bilhete de identidade", "bilhete de identidade"],
    "agregado_familiar": ["agregado familiar", "n de agregado familiar", "agregado"],
    "quantas_criancas": ["quantas criancas", "criancas", "filhos"],
    "com_quem_vive": ["com quem vive"],
    "data_nascimento": ["data de nascimento", "nascimento", "nascido em", "nasceu"],
    "local_nascimento": ["local de nascimento", "naturalidade", "natural de"],
    "data_baptismo": ["data de baptismo", "data de batismo", "baptismo", "batismo", "batizado em"],
    "local_baptismo": ["local de baptismo", "local de batismo"],
    "igreja_baptismo": ["igreja onde baptizou", "igreja onde batizou", "igreja do baptismo", "igreja de batismo"],
    "frequenta_desde": ["frequenta a igreja desde", "frequenta desde", "membro desde", "vem a igreja desde"],
    "apresentou_documento": ["apresentou documento", "carta de transferencia", "apresentou documento ou carta de transferencia"],
    "morada": ["morada", "bairro", "endereco", "municipio", "residencia"],
    "rua": ["rua", "avenida"],
    "detalhes_morada": ["detalhes da morada", "referencia da morada", "detalhes de morada"],
    "atividade_igreja": ["actividade especifica na igreja", "atividade na igreja", "actividade", "funcao na igreja", "cargo"],
    "curso_biblico": ["frequentou algum curso biblico", "curso biblico"],
    "curso_biblico_qual": ["qual curso", "qual", "qual o curso"],
    "gostaria_fazer": ["o que gostaria de fazer", "gostaria de fazer"],
    "dizimista": ["e dizimista regular", "dizimista", "dizimo"],
    "conjuge_estado": ["o conjuge e", "conjuge estado", "estado do conjuge"],
    "conjuge_frequenta": ["o conjuge frequenta os cultos na igreja", "conjuge frequenta"],
    "cultos_domesticos": ["ha cultos domesticos no lar", "cultos domesticos"],
    "dias_horas": ["dias e horas da semana", "dias e horas", "dia e hora"],
    "participantes": ["participantes"],
    "programas": ["programas da igreja que tem assistido", "programas", "programas que assiste"],
    "pontual": ["e pontual", "pontual", "pontualidade"],
    "programas_nao_participa": ["programas que nunca participou ou nao participa com regularidade", "programas que nao participa"],
    "motivos": ["motivos", "motivo"],
    "outros_meios": ["outros meios conhecidos para o crescimento espiritual", "outros meios"],
    "gostaria_visitas": ["gostaria de ter visitas de estudos biblicos ou cultos domesticos", "gostaria de visitas", "visitas"],
    "observacoes": ["observacoes", "obs", "nota", "notas"],
    "local_preenchimento": ["local do preenchimento", "local", "preenchido em"],
    "data_preenchimento": ["data do preenchimento", "data de preenchimento", "data"],
}


def _chave(t):
    t = sem_acentos(t)
    t = re.sub(r"\(.*?\)", " ", t)
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _mapa():
    m = {}
    for c in TODOS_CAMPOS:
        for texto in [c["label"], c["name"].replace("_", " "), *SINONIMOS.get(c["name"], [])]:
            k = _chave(texto)
            if k and k not in m:
                m[k] = c["name"]
    return m


_MAPA = _mapa()


def extrair_de_texto(texto):
    """Lê texto livre ("Etiqueta: valor", uma linha por campo). Não usa IA."""
    bruto, ultimo = {}, None
    linhas = []
    for l in texto.replace("\r", "").split("\n"):
        linhas.extend(re.split(r"\s*[;|]\s*", l))
    for l in linhas:
        l = re.sub(r"^[-•*\d.)\s]+(?=[A-Za-zÀ-ÿ])", "", l.strip())
        if not l:
            ultimo = None
            continue
        m = re.search(r"[:=]|\s-\s", l)
        if m and m.start() > 0:
            etiqueta = l[:m.start()]
            resto = re.sub(r"^\s*([:=]|-)\s*", "", l[m.start():]).strip()
            campo = _MAPA.get(_chave(etiqueta))
            if campo:
                if resto:
                    ant = bruto.get(campo)
                    bruto[campo] = f"{ant}, {resto}" if campo == "programas" and isinstance(ant, str) else resto
                ultimo = campo
                continue
        if ultimo:
            ant = bruto.get(ultimo)
            sep = ", " if ultimo == "programas" else " "
            bruto[ultimo] = f"{ant}{sep}{l}" if ant else l
    return normalizar_extraidos(bruto)
