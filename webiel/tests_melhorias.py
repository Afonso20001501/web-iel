import io
import shutil
import tempfile
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from membros.models import Membro
from .models import Carta, DedicacaoCrianca, Department, Photo

TMP = tempfile.mkdtemp()


def png(nome="f.png"):
    b = io.BytesIO()
    Image.new("RGB", (8, 8), "red").save(b, "PNG")
    return SimpleUploadedFile(nome, b.getvalue(), content_type="image/png")


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


class Base(TestCase):
    def setUp(self):
        cache.clear()
        self.staff = User.objects.create_user("sec", password="x", is_staff=True)
        self.comum = User.objects.create_user("comum", password="x")


class FichaPublica(Base):
    DADOS = {"nome": "Maria José", "telefone": "923000000", "genero": "Feminino"}

    def test_pagina_e_menu(self):
        r = self.client.get(reverse("membros:ficha_publica"))
        self.assertContains(r, "FICHA DE MEMBRO")
        self.assertNotContains(r, 'name="situacao"')  # campos internos não aparecem
        home = self.client.get(reverse("webiel:home"))
        for t in ("Ficha de Membro", "Dedicação de Crianças", "Pedido de Oração"):
            self.assertContains(home, t)

    @override_settings(MEDIA_ROOT=TMP)
    def test_envio_fica_pendente(self):
        r = self.client.post(reverse("membros:ficha_publica"), {**self.DADOS, "situacao": "disciplina", "estado": "aprovado"})
        self.assertEqual(r.status_code, 302)
        m = Membro.objects.get()
        self.assertEqual((m.estado, m.origem, m.situacao, m.criado_por), ("pendente", "site", "activo", None))
        self.assertEqual(m.data_preenchimento, timezone.localdate())
        self.assertContains(self.client.get(reverse("membros:ficha_publica")), "A sua ficha foi enviada")

    def test_validacoes_e_antispam(self):
        url = reverse("membros:ficha_publica")
        self.assertContains(self.client.post(url, {"nome": "Sem contacto"}), "telefone ou WhatsApp")
        self.assertContains(self.client.post(url, {**self.DADOS, "website": "http://spam"}), "Verifique os campos")
        self.assertEqual(Membro.objects.count(), 0)
        for i in range(5):
            self.client.post(url, {**self.DADOS, "nome": f"P{i}"})
        r = self.client.post(url, {**self.DADOS, "nome": "Sexta"})
        self.assertContains(r, "Demasiadas fichas")
        self.assertEqual(Membro.objects.count(), 5)

    def test_equipa_ve_origem_e_link(self):
        Membro.objects.create(nome="Rita", estado="pendente", origem="site")
        self.client.login(username="sec", password="x")
        r = self.client.get(reverse("membros:lista"))
        self.assertContains(r, "Enviada pelo membro")
        self.assertContains(r, reverse("membros:ficha_publica"))


class SituacaoEEstatisticas(Base):
    def setUp(self):
        super().setUp()
        hoje = date.today()
        Membro.objects.create(nome="Ana", genero="Feminino", estado_civil="Casado(a)", data_nascimento=hoje - timedelta(days=365 * 30 + 10), dizimista="Sim")
        Membro.objects.create(nome="Bento", genero="Masculino", situacao="disciplina", situacao_motivo="Processo em curso")
        Membro.objects.create(nome="Carlos", genero="Masculino", situacao="outros", situacao_motivo="Mudou de cidade")
        Membro.objects.create(nome="Dina", situacao="inactivo")
        Membro.objects.create(nome="Eva", estado="pendente", situacao="inactivo")  # pendente: fora das estatísticas

    def test_filtro_e_etiquetas_na_lista(self):
        self.client.login(username="sec", password="x")
        r = self.client.get(reverse("membros:lista") + "?situacao=disciplina")
        self.assertContains(r, "Bento"); self.assertNotContains(r, "Ana")
        self.assertContains(self.client.get(reverse("membros:lista")), "Estatísticas")
        self.client.logout()

    def test_estatisticas(self):
        self.assertEqual(self.client.get(reverse("membros:estatisticas")).status_code, 302)
        self.client.login(username="comum", password="x")
        self.assertEqual(self.client.get(reverse("membros:estatisticas")).status_code, 403)
        self.client.login(username="sec", password="x")
        r = self.client.get(reverse("membros:estatisticas"))
        e = r.context["e"]
        self.assertEqual(e["total"], 4)
        self.assertEqual({s["chave"]: s["n"] for s in e["situacoes"]}, {"activo": 1, "inactivo": 1, "disciplina": 1, "outros": 1})
        self.assertEqual(e["inactivos"], 3)
        self.assertEqual(e["pendentes"], 1)
        self.assertEqual(e["dizimistas"], 1)
        self.assertEqual(dict((i["rotulo"], i["n"]) for i in e["idades"]), {"30–44": 1})
        self.assertContains(r, "Processo em curso"); self.assertContains(r, "Mudou de cidade")
        self.assertContains(r, "conic-gradient")

    def test_situacao_so_para_a_equipa(self):
        m = Membro.objects.get(nome="Ana")
        self.client.login(username="sec", password="x")
        self.assertContains(self.client.get(reverse("membros:editar", args=[m.pk])), "Situação do membro na igreja")
        r = self.client.post(reverse("membros:definir_situacao", args=[m.pk]), {"situacao": "disciplina", "motivo": "Aconselhamento"})
        self.assertEqual(r.status_code, 302)
        m.refresh_from_db()
        self.assertEqual((m.situacao, m.situacao_motivo, m.situacao_desde), ("disciplina", "Aconselhamento", timezone.localdate()))
        self.client.post(reverse("membros:definir_situacao", args=[m.pk]), {"situacao": "activo"})
        m.refresh_from_db(); self.assertEqual((m.situacao, m.situacao_desde), ("activo", None))
        self.client.login(username="comum", password="x")
        self.assertEqual(self.client.post(reverse("membros:definir_situacao", args=[m.pk]), {"situacao": "inactivo"}).status_code, 403)


class Dedicacao(Base):
    DADOS = {"nome_crianca": "Davi", "data_nascimento": (date.today() - timedelta(days=400)).isoformat(), "genero": "Masculino",
             "mae": "Lúcia", "responsavel": "Lúcia", "telefone": "923111222", "pais_membros": "Sim"}

    def test_inscricao_publica(self):
        r = self.client.get(reverse("webiel:dedicacao"))
        self.assertContains(r, "DEDICAÇÃO DE CRIANÇAS"); self.assertContains(r, "btn-brand")
        self.assertEqual(self.client.post(reverse("webiel:dedicacao"), self.DADOS).status_code, 302)
        d = DedicacaoCrianca.objects.get()
        self.assertEqual((d.nome_crianca, d.estado), ("Davi", "pendente"))
        self.assertContains(self.client.get(reverse("webiel:dedicacao")), "A inscrição foi enviada")

    def test_validacoes(self):
        url = reverse("webiel:dedicacao")
        futuro = {**self.DADOS, "data_nascimento": (date.today() + timedelta(days=2)).isoformat()}
        self.assertContains(self.client.post(url, futuro), "no futuro")
        sem_pais = {k: v for k, v in self.DADOS.items() if k != "mae"}
        self.assertContains(self.client.post(url, sem_pais), "pelo menos o nome do pai ou da mãe")
        self.client.post(url, {**self.DADOS, "website": "x"})
        self.assertEqual(DedicacaoCrianca.objects.count(), 0)

    def test_gestao_no_painel(self):
        self.client.post(reverse("webiel:dedicacao"), self.DADOS)
        d = DedicacaoCrianca.objects.get()
        self.client.logout()
        self.assertEqual(self.client.get(reverse("webiel:dedicacoes")).status_code, 302)
        self.assertEqual(self.client.post(reverse("webiel:dedicacao_acao", args=[d.pk]), {"estado": "confirmada"}).status_code, 302)
        d.refresh_from_db(); self.assertEqual(d.estado, "pendente")  # sem sessão: nada muda
        self.client.login(username="sec", password="x")
        r = self.client.get(reverse("webiel:dedicacoes"))
        self.assertContains(r, "Davi"); self.assertContains(r, "wa.me/244923111222")
        self.client.post(reverse("webiel:dedicacao_acao", args=[d.pk]), {"estado": "confirmada", "data_cerimonia": "2027-02-14"})
        d.refresh_from_db(); self.assertEqual((d.estado, d.data_cerimonia), ("confirmada", date(2027, 2, 14)))
        self.assertContains(self.client.get(reverse("webiel:dashboard")), "Dedicação de crianças")
        self.client.post(reverse("webiel:dedicacao_acao", args=[d.pk]), {"apagar": "1"})
        self.assertEqual(DedicacaoCrianca.objects.count(), 0)


@override_settings(MEDIA_ROOT=TMP)
class FotosMultiplas(Base):
    def setUp(self):
        super().setUp()
        self.dep = Department.objects.create(name="Mocidade", slug="mocidade")
        self.client.login(username="sec", password="x")

    def test_varias_fotos_de_uma_vez(self):
        r = self.client.post(reverse("webiel:criar_foto"), {"image": [png("a.png"), png("b.png"), png("c.png"), png("d.png"), png("e.png")],
                                                            "department": self.dep.pk, "description": "Retiro"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Photo.objects.filter(department=self.dep).count(), 5)
        self.assertContains(self.client.get(reverse("webiel:criar_foto")), "multiple")

    def test_limite_e_tipo(self):
        r = self.client.post(reverse("webiel:criar_foto"), {"image": [png(f"{i}.png") for i in range(6)], "department": self.dep.pk})
        self.assertEqual(r.status_code, 200); self.assertEqual(Photo.objects.count(), 0)
        self.assertContains(r, "no máximo 5 fotos")
        r = self.client.post(reverse("webiel:criar_foto"), {"image": [SimpleUploadedFile("x.png", b"nao e imagem", content_type="image/png")], "department": self.dep.pk})
        self.assertEqual(Photo.objects.count(), 0)
        r = self.client.post(reverse("webiel:criar_foto"), {"image": [png()], "department": self.dep.pk})
        self.assertEqual(Photo.objects.count(), 1)


class CartasEPedidoETema(Base):
    def test_grafico_de_cartas(self):
        antiga = timezone.now() - timedelta(days=10)
        c1 = Carta.objects.create(nome="A", email="a@a.pt", destino="X", objectivo="Y", tipo_carta="Recomendação", telefone="1", outras_inf="-")
        Carta.objects.filter(pk=c1.pk).update(data_solicitacao=antiga)
        c2 = Carta.objects.create(nome="B", email="b@a.pt", destino="X", objectivo="Y", tipo_carta="Recomendação", telefone="1", outras_inf="-", foi_feita=True)
        Carta.objects.filter(pk=c2.pk).update(data_solicitacao=timezone.now() - timedelta(days=3), data_conclusao=timezone.now() - timedelta(days=1))
        self.client.login(username="sec", password="x")
        r = self.client.get(reverse("webiel:dashboard"))
        s = r.context["secretaria"]
        self.assertEqual((s["cartas_total"], s["taxa_conclusao"], s["cartas_atrasadas"], s["tempo_medio_dias"]), (2, 50, 1, 2.0))
        self.assertEqual(s["situacao_por_tipo"][0]["tipo"], "Recomendação")
        self.assertContains(r, "Situação das cartas"); self.assertContains(r, "conic-gradient"); self.assertContains(r, "pc-plot"); self.assertContains(r, "pc-tipo")

    def test_pedido_de_oracao_igual_ao_contacto(self):
        r = self.client.get(reverse("membros:pedido_publico"))
        for t in ("contat-content-form", "section-heading", "btn btn-brand", "Deixe o seu pedido de oração", 'placeholder="Nome Completo"'):
            self.assertContains(r, t)
        self.client.post(reverse("membros:pedido_publico"), {"tipo": "oracao", "nome": "Z", "telefone": "9", "mensagem": "Orem por mim"})
        from membros.models import Pedido
        self.assertEqual(Pedido.objects.filter(origem="site").count(), 1)

    def test_botao_de_tema_em_todas_as_paginas_do_painel(self):
        self.client.login(username="sec", password="x")
        for n in ("webiel:dashboard", "webiel:conteudo", "webiel:dedicacoes", "webiel:criar_foto", "membros:lista", "membros:estatisticas", "webiel:cartas_pendentes"):
            r = self.client.get(reverse(n))
            self.assertContains(r, 'id="pn-theme"', msg_prefix=n)
            self.assertContains(r, "pn-tema", msg_prefix=n)
        self.assertContains(self.client.get(reverse("webiel:dedicacoes")), "Dedicação de Crianças")


class Retoques(Base):
    def test_cabecalho_com_icones_de_tema_e_sair(self):
        self.client.login(username="sec", password="x")
        for n in ("webiel:dashboard", "membros:lista", "webiel:cartas_pendentes", "webiel:criar_foto"):
            r = self.client.get(reverse(n))
            self.assertContains(r, 'id="pn-theme"', msg_prefix=n)
            self.assertContains(r, 'bi-sun-fill'); self.assertContains(r, 'bi-moon-stars-fill')
            self.assertContains(r, 'aria-label="Sair"'); self.assertContains(r, 'bi-box-arrow-right')
            self.assertNotContains(r, ">Sair<", msg_prefix=n)       # sem texto, só o ícone
            self.assertNotContains(r, "Tema escuro</span>", msg_prefix=n)
            self.assertContains(r, "painel.css", msg_prefix=n); self.assertContains(r, "?v=")  # evita o CSS antigo em cache

    def test_ficha_publica_em_dois_passos(self):
        r = self.client.get(reverse("membros:ficha_publica"))
        self.assertContains(r, 'data-step="1"'); self.assertContains(r, 'data-step="2"')
        self.assertContains(r, "data-next"); self.assertContains(r, "data-back")
        self.assertContains(r, "PARTE I"); self.assertContains(r, "PARTE II")
        self.assertContains(r, "fp-opt")                       # opções a renderizar sem sobreposição
        self.assertContains(r, "Culto das 8:00")
        # erro no passo 2 devolve a página com o erro marcado
        r = self.client.post(reverse("membros:ficha_publica"), {"nome": "X", "telefone": "9", "data_preenchimento": "lixo"})
        self.assertContains(r, "fp-err")
        self.assertEqual(Membro.objects.count(), 0)

    def test_bloco_das_cartas_novo(self):
        Carta.objects.create(nome="A", email="a@a.pt", destino="X", objectivo="Y", tipo_carta="Transferência", telefone="1", outras_inf="-")
        self.client.login(username="sec", password="x")
        r = self.client.get(reverse("webiel:dashboard"))
        for t in ("pc-ring", "pc-tiles", "pc-plot", "pc-tipos", "Evolução mensal", "Situação por tipo de carta"):
            self.assertContains(r, t)
