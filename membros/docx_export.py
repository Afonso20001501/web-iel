"""Exportação da ficha para Word (.docx), igual ao documento oficial."""
import io

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from .ficha import IGREJA_PADRAO, data_extenso, formatar_data


class _P:
    def __init__(self, doc, align=None, before=0, after=6):
        self.p = doc.add_paragraph()
        pf = self.p.paragraph_format
        pf.space_before, pf.space_after, pf.line_spacing = Pt(before), Pt(after), 1.5
        if align is not None:
            self.p.alignment = align

    def t(self, texto, bold=False, italic=False):
        r = self.p.add_run(texto)
        r.bold, r.italic = bold, italic
        return self

    def v(self, valor, minimo=16):
        """Resposta a negrito sobre linha sublinhada."""
        txt = (valor or "").strip()
        if txt:
            r = self.p.add_run(f" {txt} ")
            r.bold, r.underline, r.font.size = True, True, Pt(12)
            falta = max(minimo - len(txt), 4)
        else:
            falta = minimo
        self.p.add_run(" " * falta).underline = True
        return self

    def sn(self, valor):
        return self.t(" Sim ").v("X" if valor == "Sim" else "", 4).t(" Não ").v("X" if valor == "Não" else "", 4)


def _faixa(doc, texto):
    p = doc.add_paragraph()
    p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(12), Pt(8)
    r = p.add_run(f" {texto} ")
    r.bold, r.font.size = True, Pt(12)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "D1D1D1")
    p._p.get_or_add_pPr().append(shd)


def construir_documento(m):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(1.9)
    estilo = doc.styles["Normal"]
    estilo.font.name, estilo.font.size = "Arial", Pt(10)
    J = WD_ALIGN_PARAGRAPH.JUSTIFY
    C = WD_ALIGN_PARAGRAPH.CENTER

    _P(doc, C).t("União de Igrejas Evangélicas de Angola (U.I.E.A)", bold=True)
    _P(doc, C, 6).t("Igreja Evangélica d").v(m.igreja_local or IGREJA_PADRAO, 22)
    _P(doc, C, 8, 6).t("FICHA DE MEMBRO Nº", bold=True).v(m.ficha_numero, 8)
    if m.foto:
        try:
            doc.add_paragraph().alignment = C
            doc.paragraphs[-1].add_run().add_picture(m.foto.path, width=Cm(2.7), height=Cm(3.6))
        except Exception:
            pass

    _faixa(doc, "PARTE I – IDENTIFICAÇÃO:")
    _P(doc, J).t("Nome ").v(m.nome, 30).t(" Género ").v(m.genero, 10).t(" Estado Civil ").v(m.estado_civil, 12)
    _P(doc, J).t("Cônjuge ").v(m.conjuge, 24).t(" Data do Matrimónio ").v(formatar_data(m.data_matrimonio), 12)
    _P(doc, J).t("Filiação ").v(m.filiacao_pai, 22).t(" e ").v(m.filiacao_mae, 22)
    _P(doc, J).t("Profissão ").v(m.profissao, 18).t(" Situação profissional actual ").v(m.situacao_profissional, 18)
    _P(doc, J).t("Local de trabalho ").v(m.local_trabalho, 44)
    _P(doc, J).t("Nível de Escolaridade ").v(m.escolaridade, 18).t(" E-mail ").v(m.email, 24)
    _P(doc, J).t("Whatsapp ").v(m.whatsapp, 14).t(" Facebook ").v(m.facebook, 14).t(" Instagram ").v(m.instagram, 14)
    _P(doc, J).t("Nº do B.I. ").v(m.numero_bi, 18).t(" Número de agregado familiar ").v(m.agregado_familiar, 6)\
        .t(" (Quantas crianças? ").v(m.quantas_criancas, 6).t(")")
    _P(doc, J).t("Com quem vive? ").v(m.com_quem_vive, 40)
    _P(doc, J).t("Data de nascimento ").v(formatar_data(m.data_nascimento), 12).t(" Local ").v(m.local_nascimento, 26)
    _P(doc, J).t("Data de baptismo ").v(formatar_data(m.data_baptismo), 12).t(" Local de baptismo ").v(m.local_baptismo, 16)\
        .t(" Igreja ").v(m.igreja_baptismo, 16)
    _P(doc, J).t("Frequenta a igreja desde ").v(formatar_data(m.frequenta_desde), 12)
    _P(doc, J).t("Apresentou algum documento ou carta de transferência?").sn(m.apresentou_documento)
    _P(doc, J).t("Morada ").v(m.morada, 16).t(" Rua ").v(m.rua, 16).t(" Telefone ").v(m.telefone, 12).t(" / ").v(m.telefone2, 12)
    _P(doc, J).t("Detalhes da morada ").v(m.detalhes_morada, 44)

    _faixa(doc, "PARTE II – TESTEMUNHO/VIDA CRISTÃ:")
    _P(doc, J).t("Actividade específica na igreja ").v(m.atividade_igreja, 30).t(" (diácono, corista, zelador, professor de EBD, EBC, etc.)", italic=True)
    _P(doc, J).t("Frequentou algum curso bíblico?").sn(m.curso_biblico).t(". Qual? ").v(m.curso_biblico_qual, 24)
    _P(doc, J).t("O que gostaria de fazer? ").v(m.gostaria_fazer, 40)
    _P(doc, J).t("É dizimista regular:").sn(m.dizimista)
    _P(doc, J).t("O cônjuge é ").v(m.conjuge_estado, 18).t(" (membro, catecúmeno, ouvinte, ateu)", italic=True)\
        .t(" e frequenta os cultos na igreja: ").v(m.conjuge_frequenta, 8)
    _P(doc, J).t("Há cultos domésticos no lar?").sn(m.cultos_domesticos).t(" Dias e horas de semana ").v(m.dias_horas, 24)
    _P(doc, J).t("Participantes ").v(m.participantes, 40)
    _P(doc, J).t("Tem assistido os seguintes programas da igreja: ").v(m.programas_texto, 40)
    _P(doc, J).t("É pontual:").sn(m.pontual)
    _P(doc, J).t("Programas que nunca participou ou que não participa com regularidade: ").v(m.programas_nao_participa, 40)
    _P(doc, J).t("Motivos ").v(m.motivos, 40).t(" (falta de interesse, falta de tempo, etc.)", italic=True)
    _P(doc, J).t("Outros meios que conhece para o crescimento espiritual: ").v(m.outros_meios, 40)
    _P(doc, J).t("Gostaria de ter visitas de Estudos Bíblicos ou Cultos Domésticos?").sn(m.gostaria_visitas)
    _P(doc, J).t("Observações: ").v(m.observacoes, 44)
    _P(doc, J, 12).t("Assinatura legível ").v("", 40)
    _P(doc, J).v(m.local_preenchimento, 18).t(", aos ").v(data_extenso(m.data_preenchimento), 26)
    _P(doc, J, 12).t("O Pastor ").v("", 20).t("     O (A) Secretário (a) ").v("", 20)
    _P(doc, J, 12).t("Ora, a fé é o firme fundamento das coisas que se esperam e a prova das coisas que não se vêem. "
                     "Ora, sem fé é impossível agradar a Deus porque é necessário que aquele que se aproxima de Deus "
                     "creia que ele existe e é galardoador dos que o buscam (Hebreus 11:1 e 6).", italic=True)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
