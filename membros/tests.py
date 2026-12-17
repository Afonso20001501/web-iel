import io
from datetime import date

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from .celebracoes import celebracoes_do_mes, gerar_calendario, nome_bodas
from .ficha import extrair_de_texto, normalizar_data, tempo_desde
from .models import Membro, Pedido


class FichaTexto(TestCase):
    def test_datas(self):
        self.assertEqual(normalizar_data("12/03/1985"), "1985-03-12")
        self.assertEqual(normalizar_data("5 de Maio de 2001"), "2001-05-05")

    def test_texto_livre(self):
        r = extrair_de_texto("Nome: Maria José\nGénero: f\nData de nascimento: 12/03/1985\nÉ dizimista regular: sim\n"
                             "Programas: Culto das 8, Cultos de oração\nEmail: x@y.ao")
        self.assertEqual(r["nome"], "Maria José")
        self.assertEqual(r["genero"], "Feminino")
        self.assertEqual(r["data_nascimento"], "1985-03-12")
        self.assertEqual(r["dizimista"], "Sim")
        self.assertEqual(r["programas"], ["Culto das 8:00 às 9:30", "Cultos de oração"])

    def test_tempo(self):
        self.assertEqual(tempo_desde(date(2020, 1, 15), date(2022, 3, 20)), "2 anos e 2 meses")

    def test_bodas(self):
        self.assertEqual(nome_bodas(25), "Bodas de Prata")


class Fluxo(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("adm", password="x", is_staff=True)
        self.normal = User.objects.create_user("zé", password="x")
        self.m = Membro.objects.create(nome="Ana Silva", genero="Feminino", data_nascimento=date(1990, 5, 3),
                                       data_matrimonio=date(2000, 5, 20), conjuge="João", programas=["Cultos de oração"],
                                       dizimista="Sim", ficha_numero="21", estado="aprovado")

    def test_paginas_equipa(self):
        self.client.force_login(self.admin)
        for nome, args in [("lista", []), ("criar", []), ("detalhe", [self.m.pk]), ("editar", [self.m.pk]),
                           ("imprimir", [self.m.pk]), ("aniversarios", []), ("pedidos", []), ("administracao", [])]:
            r = self.client.get(reverse(f"membros:{nome}", args=args))
            self.assertEqual(r.status_code, 200, nome)
        r = self.client.get(reverse("membros:aniversarios") + "?mes=5")
        self.assertContains(r, "Aniversário de Ana Silva")
        self.assertContains(r, "Bodas de")

    def test_ficha_impressa_mostra_dados(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("membros:detalhe", args=[self.m.pk]))
        for txt in ["Ana Silva", "03/05/1990", "Cultos de oração", "Ficha de Membro Nº", "Hebreus 11:1"]:
            self.assertContains(r, txt)

    def test_criar_e_editar(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("membros:criar"), {"nome": "Pedro", "igreja_local": "Igreja Evangélica do Lubango",
                             "data_nascimento": "1980-01-02", "dizimista": "Sim", "programas": ["Cultos de oração", "Encontro de Homens"]})
        self.assertEqual(r.status_code, 302, getattr(r, "context", None) and r.context["form"].errors)
        p = Membro.objects.get(nome="Pedro")
        self.assertEqual(p.programas, ["Cultos de oração", "Encontro de Homens"])
        self.assertEqual(p.estado, "aprovado")
        r = self.client.post(reverse("membros:editar", args=[p.pk]), {"nome": "Pedro Jr", "igreja_local": "X"})
        self.assertEqual(r.status_code, 302)

    def test_conta_normal_fica_pendente_se_puder_criar(self):
        from django.contrib.auth.models import Permission
        self.normal.user_permissions.add(Permission.objects.get(codename="add_membro"))
        self.client.force_login(self.normal)
        self.client.post(reverse("membros:criar"), {"nome": "Novo"})
        self.assertEqual(Membro.objects.get(nome="Novo").estado, "pendente")
        self.assertEqual(self.client.get(reverse("membros:lista")).status_code, 403)

    def test_word(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("membros:word", args=[self.m.pk]))
        self.assertEqual(r.status_code, 200)
        from docx import Document
        txt = "\n".join(p.text for p in Document(io.BytesIO(r.content)).paragraphs)
        self.assertIn("Ana Silva", txt)
        self.assertIn("PARTE II", txt)

    def test_aprovar_apagar(self):
        self.client.force_login(self.admin)
        self.m.estado = "pendente"; self.m.save()
        self.client.post(reverse("membros:aprovar", args=[self.m.pk]))
        self.m.refresh_from_db(); self.assertEqual(self.m.estado, "aprovado")
        self.client.post(reverse("membros:apagar", args=[self.m.pk]))
        self.assertFalse(Membro.objects.filter(pk=self.m.pk).exists())

    def test_ler_texto_e_igreja(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("membros:ler_texto"), {"texto": "Nome: Rui\nTelefone: 923"})
        self.assertEqual(r.json()["campos"], {"nome": "Rui", "telefone": "923"})
        r = self.client.post(reverse("membros:igreja_nova"), {"nome": "Igreja do Sul", "pastor": "P"})
        self.assertEqual(r.json()["nome"], "Igreja do Sul")
        r = self.client.get(reverse("membros:criar"))
        self.assertContains(r, "Igreja do Sul")

    def test_pedido_publico_vem_do_site(self):
        from django.core.cache import cache
        cache.clear()
        url = reverse("membros:pedido_publico")
        self.assertEqual(self.client.get(url).status_code, 200)       # sem login
        r = self.client.post(url, {"tipo": "oracao", "nome": "Visitante", "telefone": "923111222", "mensagem": "Orem pela minha família"})
        self.assertEqual(r.status_code, 302)
        p = Pedido.objects.get()
        self.assertEqual((p.origem, p.estado, p.nome), ("site", "pendente", "Visitante"))
        self.assertContains(self.client.get(url), "foi enviado")

    def test_pedido_publico_antispam(self):
        from django.core.cache import cache
        cache.clear()
        url = reverse("membros:pedido_publico")
        r = self.client.post(url, {"tipo": "oracao", "mensagem": "Spam spam spam", "website": "http://x"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Pedido.objects.count(), 0)
        for i in range(6):
            self.client.post(url, {"tipo": "oracao", "mensagem": f"Pedido numero {i}"})
        self.assertEqual(Pedido.objects.count(), 5)

    def test_caixa_de_pedidos_so_equipa(self):
        Pedido.objects.create(nome="A", telefone="923111222", mensagem="Orem por mim")
        p = Pedido.objects.get()
        self.client.force_login(self.normal)
        self.assertEqual(self.client.get(reverse("membros:pedidos")).status_code, 403)
        self.assertEqual(self.client.post(reverse("membros:pedido_estado", args=[p.pk]), {"estado": "tratado"}).status_code, 403)
        self.client.force_login(self.admin)
        r = self.client.get(reverse("membros:pedidos"))
        self.assertContains(r, "Orem por mim"); self.assertContains(r, "wa.me/244923111222")
        self.client.post(reverse("membros:pedido_estado", args=[p.pk]), {"estado": "tratado", "resposta": "Oramos"})
        p.refresh_from_db(); self.assertEqual((p.estado, p.resposta), ("tratado", "Oramos"))

    def test_calendario(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("membros:calendario_gerar"))
        link = self.client.get(reverse("membros:aniversarios")).context["link_calendario"]
        self.client.logout()
        r = self.client.get(link)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"SUMMARY:Anivers", r.content)
        self.assertEqual(self.client.get(reverse("membros:calendario_publico", args=["0" * 64])).status_code, 401)
        # substituir desactiva o anterior
        self.client.force_login(self.admin)
        self.client.post(reverse("membros:calendario_gerar"))
        self.client.logout()
        self.assertEqual(self.client.get(link).status_code, 401)

    def test_papeis(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("membros:definir_papel"), {"user": self.normal.pk, "papel": "secretaria", "activo": "1"})
        self.assertTrue(self.normal.groups.filter(name="IEL - Secretaria de Membros").exists())
        self.client.post(reverse("membros:definir_papel"), {"user": self.normal.pk, "papel": "admin", "activo": "1"})
        self.assertEqual(self.client.get(reverse("membros:administracao")).status_code, 200)

    def test_sem_login(self):
        self.assertEqual(self.client.get(reverse("membros:lista")).status_code, 302)
