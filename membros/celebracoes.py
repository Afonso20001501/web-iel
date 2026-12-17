"""Aniversários natalícios e de casamento, bodas e mensagens pastorais (sem IA)."""
from dataclasses import dataclass
from datetime import date
from urllib.parse import quote, urlencode

from .ficha import MESES

BODAS = {1: "Papel", 2: "Algodão", 3: "Trigo", 4: "Flores", 5: "Madeira", 6: "Perfume", 7: "Latão", 8: "Barro",
         9: "Cerâmica", 10: "Estanho", 11: "Aço", 12: "Seda", 13: "Renda", 14: "Marfim", 15: "Cristal",
         20: "Porcelana", 25: "Prata", 30: "Pérola", 35: "Coral", 40: "Rubi", 45: "Rubi", 50: "Ouro",
         55: "Ametista", 60: "Diamante", 65: "Platina", 70: "Vinho", 75: "Brilhante"}


def nome_bodas(anos):
    if anos <= 0:
        return "Casamento"
    return f"Bodas de {BODAS[anos]}" if anos in BODAS else f"Bodas de {anos} anos"


@dataclass
class Celebracao:
    tipo: str            # "nascimento" | "casamento"
    membro: object
    dia: int
    mes: int
    anos: int
    bodas: str
    data: date


@dataclass
class Contexto:
    igreja: str
    pastor: str = ""
    site: str = ""


def celebracoes_do_mes(membros, mes, ano=None):
    ano = ano or date.today().year
    nasc, casa = [], []
    for m in membros:
        d = m.data_nascimento
        if d and d.month == mes:
            nasc.append(Celebracao("nascimento", m, d.day, mes, ano - d.year, "", d))
        d = m.data_matrimonio
        if d and d.month == mes:
            anos = ano - d.year
            casa.append(Celebracao("casamento", m, d.day, mes, anos, nome_bodas(anos), d))
    chave = lambda c: (c.dia, c.membro.nome.casefold())
    return sorted(nasc, key=chave), sorted(casa, key=chave)


def primeiro_nome(nome):
    p = (nome or "").split()
    p = p[0] if p else (nome or "")
    return p.capitalize() if p.isupper() else p


def _feminino(c):
    return (c.membro.genero or "").lower().startswith("f")


def tratamento(c, v):
    if c.tipo == "casamento":
        return ["queridos irmãos", "santos e queridos irmãos", "irmãos amados no Senhor"][v % 3]
    if not c.membro.genero:
        return "irmão/irmã amado(a) no Senhor"
    formas = (["querida irmã", "santa e querida irmã", "irmã amada no Senhor"] if _feminino(c)
              else ["querido irmão", "santo e querido irmão", "irmão amado no Senhor"])
    return formas[v % 3]


VERS_ANIV = [
    "«Bendize, ó minha alma, ao Senhor, e não te esqueças de nenhum dos seus benefícios.» (Salmo 103:2)",
    "«Os teus olhos viram o meu corpo ainda informe, e no teu livro estavam escritos todos os dias que me foram destinados.» (Salmo 139:16)",
    "«Até à vossa velhice, Eu serei o mesmo, e ainda até às cãs, Eu vos carregarei.» (Isaías 46:4)",
    "«O Senhor te abençoe e te guarde.» (Números 6:24)",
]
VERS_CAS = [
    "«O que Deus uniu não o separe o homem.» (Mateus 19:6)",
    "«Melhor é serem dois do que um... e o cordão de três dobras não se quebra tão depressa.» (Eclesiastes 4:9,12)",
    "«Vivei com alegria com a esposa que amas, todos os dias da tua vida.» (Eclesiastes 9:9)",
    "«O amor tudo sofre, tudo crê, tudo espera, tudo suporta.» (1 Coríntios 13:7)",
]


def _escolher(chave):
    soma = 0
    for ch in chave:
        soma = (soma * 31 + ord(ch)) % 9973
    return soma


def mensagem_pastoral(c, ctx, ano=None):
    ano = ano or date.today().year
    v = _escolher(c.membro.nome + c.data.isoformat())
    ano_cel = c.data.year + c.anos
    trato = tratamento(c, v)
    nome = primeiro_nome(c.membro.nome)
    assinatura = "\n".join(l for l in ["", "Com carinho pastoral,",
                                       f"Pastor {ctx.pastor}" if ctx.pastor else "O Pastor",
                                       ctx.igreja, ctx.site] if l is not None).rstrip("\n")
    if c.tipo == "casamento":
        casal = f"{nome} e {primeiro_nome(c.membro.conjuge)}" if c.membro.conjuge else nome
        bodas = f" — {c.bodas}" if c.bodas else ""
        anos = f"{c.anos} {'ano' if c.anos == 1 else 'anos'} de casamento" if c.anos else "mais um ano de casamento"
        aberturas = [f"Graça e paz, {trato} {casal}!", f"Paz do Senhor, {trato} {casal}!",
                     f"A paz de Cristo esteja convosco, {trato} {casal}!"]
        corpos = [
            f"Com muita alegria celebramos convosco {anos}{bodas}. Damos graças a Deus pelo lar que construíram, pelo testemunho que dão à igreja e pelo amor que se renova todos os dias.",
            f"É com gratidão que a igreja se alegra convosco por {anos}{bodas}. Que o Senhor continue a ser o centro do vosso lar, a vossa força nas dificuldades e a vossa alegria em cada nova etapa.",
            f"Celebramos hoje {anos}{bodas}. Que o Deus da aliança guarde o vosso amor, abençoe os vossos filhos e faça do vosso lar um altar de oração e de bênção para muitos.",
        ]
        vers = VERS_CAS
    else:
        idade = f" pelos teus {c.anos} anos de vida" if c.anos else " por mais um ano de vida"
        aberturas = [f"Graça e paz, {trato} {nome}!", f"Paz do Senhor, {trato} {nome}!",
                     f"Feliz aniversário, {trato} {nome}!"]
        corpos = [
            f"Em nome da igreja, damos graças a Deus{idade}. Que o Senhor te conceda saúde, sabedoria e paz, e que a Sua presença te acompanhe em cada passo deste novo ano.",
            f"Hoje a igreja alegra-se contigo e agradece a Deus{idade}. Que o Senhor multiplique a Sua graça sobre ti, sobre a tua família e sobre tudo o que as tuas mãos fizerem.",
            f"Louvamos a Deus{idade} e pela tua vida no meio de nós. Que este novo ano seja de crescimento espiritual, de bênçãos abundantes e de muita alegria no serviço do Senhor.",
        ]
        vers = VERS_ANIV
    return "\n".join([aberturas[v % 3], "", corpos[(v >> 2) % 3], "", vers[(v + ano_cel) % len(vers)], assinatura])


def titulo_celebracao(c):
    n = c.membro.nome
    if c.tipo == "casamento":
        casal = f"{n} e {c.membro.conjuge}" if c.membro.conjuge else n
        return f"Aniversário de casamento — {casal}" + (f" ({c.bodas})" if c.bodas else "")
    return f"Aniversário de {n}" + (f" ({c.anos} anos)" if c.anos else "")


def link_google_calendar(c, ctx, ano=None):
    from datetime import timedelta
    ano = ano or date.today().year
    try:
        ini = date(ano, c.mes, c.dia)
    except ValueError:      # 29 de Fevereiro em ano comum
        ini = date(ano, 3, 1)
    fim = ini + timedelta(days=1)
    params = urlencode({"action": "TEMPLATE", "text": titulo_celebracao(c),
                        "dates": f"{ini:%Y%m%d}/{fim:%Y%m%d}", "details": mensagem_pastoral(c, ctx),
                        "location": ctx.igreja, "recur": "RRULE:FREQ=YEARLY", "ctz": "Africa/Luanda"})
    return f"https://calendar.google.com/calendar/render?{params}"


def numero_whatsapp(valor):
    if not valor:
        return None
    d = "".join(ch for ch in valor if ch.isdigit())
    if len(d) < 9:
        return None
    return d if d.startswith("244") else "244" + d[-9:]


def link_whatsapp(numero, mensagem):
    t = quote(mensagem, safe="")
    return f"https://wa.me/{numero}?text={t}" if numero else f"https://wa.me/?text={t}"


def link_email(email, assunto, mensagem):
    return f"mailto:{email or ''}?subject={quote(assunto, safe='')}&body={quote(mensagem, safe='')}"


# --- calendário .ics -------------------------------------------------------

def _esc(t):
    return t.replace("\\", "\\\\").replace("\r\n", "\n").replace("\n", "\\n").replace(";", "\\;").replace(",", "\\,")


def _dobrar(linha):
    partes, atual, n = [], "", 0
    for ch in linha:
        b = len(ch.encode())
        if n + b > 74:
            partes.append(atual)
            atual, n = " ", 1
        atual += ch
        n += b
    partes.append(atual)
    return "\r\n".join(partes)


def gerar_calendario(membros, ano=None):
    from datetime import timedelta
    ano = ano or date.today().year
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Fichas de Membros//Calendario Pastoral//PT",
         "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Aniversários da igreja",
         "REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H"]
    for mes in range(1, 13):
        nasc, casa = celebracoes_do_mes(membros, mes, ano)
        for c in nasc + casa:
            a = ano
            if mes == 2 and c.dia == 29:
                while not (a % 4 == 0 and (a % 100 != 0 or a % 400 == 0)):
                    a += 1
            ini = date(a, mes, c.dia)
            fim = ini + timedelta(days=1)
            titulo = (f"Aniversário de {c.membro.nome}" if c.tipo == "nascimento" else
                      f"Aniversário de casamento — {c.membro.nome}" + (f" e {c.membro.conjuge}" if c.membro.conjuge else ""))
            L += ["BEGIN:VEVENT", f"UID:{c.tipo}-{c.membro.pk}@fichas-membros", f"DTSTAMP:{ano}0101T000000Z",
                  f"DTSTART;VALUE=DATE:{ini:%Y%m%d}", f"DTEND;VALUE=DATE:{fim:%Y%m%d}", "RRULE:FREQ=YEARLY",
                  f"SUMMARY:{_esc(titulo)}", "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-PT12H",
                  f"DESCRIPTION:{_esc(titulo)}", "END:VALARM", "END:VEVENT"]
    L.append("END:VCALENDAR")
    return "\r\n".join(_dobrar(l) for l in L) + "\r\n"
