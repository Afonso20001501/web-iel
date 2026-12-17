from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from membros.models import Membro, Pedido


class PainelIntegrado(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user("sec", password="x", is_staff=True)
        self.outro = User.objects.create_user("outro", password="x")
        Membro.objects.create(nome="Ana", estado="pendente")
        Pedido.objects.create(nome="V", mensagem="Orem por mim")

    def test_paginas_publicas(self):
        for n in ["webiel:home", "webiel:contato", "membros:pedido_publico"]:
            self.assertEqual(self.client.get(reverse(n)).status_code, 200, n)
        self.assertContains(self.client.get(reverse("webiel:contato")), "Enviar pedido de oração")
        self.assertContains(self.client.get(reverse("webiel:home")), "Pedido de Oração")

    def test_dashboard_mostra_membros_e_menu(self):
        self.client.force_login(self.staff)
        r = self.client.get(reverse("webiel:dashboard"))
        self.assertContains(r, "Painel de Gestão")
        self.assertContains(r, "Requer a sua atenção")
        self.assertContains(r, "pedidos de oração por tratar")
        self.assertContains(r, "fichas de membros por aprovar")
        self.assertContains(r, "Comunidade")
        self.assertContains(r, "Fichas de Membros")      # menu do cabeçalho
        self.assertContains(r, 'pn-badge')

    def test_cabecalho_igual_em_todas_as_paginas_do_painel(self):
        self.client.force_login(self.staff)
        for n in ["dashboard", "cartas_pendentes", "cartas_feitas", "cartas_recebidas", "nubentes", "inscricoes", "banco_de_alimentacao",
                  "publicacoes", "publicacao_criar", "criar_foto", "mensagens_newsletter"]:
            r = self.client.get(reverse(f"webiel:{n}"))
            self.assertEqual(r.status_code, 200, n)
            self.assertContains(r, 'class="pn-top"', msg_prefix=n)
            self.assertContains(r, reverse("membros:pedidos"), msg_prefix=n)

    def test_conta_sem_acesso_a_membros_nao_ve_o_grupo(self):
        self.client.force_login(self.outro)
        r = self.client.get(reverse("webiel:dashboard"))
        self.assertNotContains(r, "Comunidade")
        self.assertNotContains(r, reverse("membros:pedidos"))

    def test_navegacao_de_volta_ao_painel(self):
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse("membros:lista")), reverse("webiel:dashboard"))

    def test_cartas_pendentes_filtra_por_ajax(self):
        from webiel.models import Carta
        Carta.objects.create(nome="Rui", email="r@x.ao", destino="Luanda", objectivo="x", tipo_carta="Transferência", telefone="9", outras_inf="-")
        self.client.force_login(self.staff)
        r = self.client.get(reverse("webiel:cartas_pendentes") + "?search=Rui", HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(r.json()["total_pendentes"], 1)
        self.assertContains(self.client.get(reverse("webiel:dashboard")), "Cartas pendentes por tipo")

    def test_dashboard_vazio_e_menu_movel(self):
        Membro.objects.all().delete(); Pedido.objects.all().delete()
        self.client.force_login(self.staff)
        r = self.client.get(reverse("webiel:dashboard"))
        self.assertContains(r, "Tudo em dia")
        self.assertContains(r, 'id="pn-burger"')
        self.assertContains(r, 'name="viewport"')


class ConteudoDoSite(TestCase):
    """Notícias, actividades dos departamentos e transmissão em direto geridas no painel."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from .models import Department
        self.u = get_user_model().objects.create_user('adm', password='x', is_staff=True)
        self.client.login(username='adm', password='x')
        for slug in ('mocidade', 'sociedade-de-homens', 'sociedade-de-senhoras', 'demd', 'musica', 'adolescentes'):
            Department.objects.get_or_create(slug=slug, defaults={'name': slug})

    def test_youtube_formatos(self):
        from .youtube import extrair_video_id as x
        i = 'dQw4w9WgXcQ'
        for url in ('https://www.youtube.com/watch?v=%s&t=5' % i, 'https://youtu.be/%s?si=a' % i,
                    'https://www.youtube.com/live/%s' % i, 'https://www.youtube.com/embed/%s' % i,
                    'https://m.youtube.com/watch?v=%s' % i, 'youtube.com/watch?v=%s' % i, i):
            self.assertEqual(x(url), i, url)
        for mau in ('', 'https://exemplo.com/watch?v=%s' % i, 'https://youtube.com/watch?v=curto', 'lixo'):
            self.assertEqual(x(mau), '', mau)

    def test_transmissao_publica_aparece_no_site(self):
        from .models import Transmissao
        self.assertContains(self.client.get('/'), 'Em breve publicaremos')
        r = self.client.post('/conteudo/transmissao/', {'url': 'https://youtu.be/dQw4w9WgXcQ', 'titulo': 'Culto de Domingo', 'activo': 'on'})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Transmissao.em_destaque().video_id, 'dQw4w9WgXcQ')
        home = self.client.get('/')
        self.assertContains(home, 'youtube.com/embed/dQw4w9WgXcQ')
        self.assertContains(home, 'Culto de Domingo')
        self.assertNotContains(home, 'QajqV0MLpaY')

    def test_so_uma_transmissao_activa_e_link_invalido(self):
        from .models import Transmissao
        self.client.post('/conteudo/transmissao/', {'url': 'https://youtu.be/AAAAAAAAAAA', 'activo': 'on'})
        self.client.post('/conteudo/transmissao/', {'url': 'https://youtu.be/BBBBBBBBBBB', 'activo': 'on'})
        self.assertEqual(Transmissao.objects.filter(activo=True).count(), 1)
        self.assertEqual(Transmissao.em_destaque().video_id, 'BBBBBBBBBBB')
        r = self.client.post('/conteudo/transmissao/', {'url': 'https://exemplo.com/x'})
        self.assertContains(r, 'Link do YouTube inválido')
        antiga = Transmissao.objects.get(video_id='AAAAAAAAAAA')
        self.client.post('/conteudo/transmissao/%d/mostrar/' % antiga.pk)
        self.assertEqual(Transmissao.em_destaque().video_id, 'AAAAAAAAAAA')
        self.client.post('/conteudo/transmissao/%d/apagar/' % antiga.pk)
        self.assertIsNone(Transmissao.em_destaque())

    def test_actividade_criada_no_painel_aparece_na_pagina_do_departamento(self):
        from .forms import DEPARTAMENTOS
        from django.urls import reverse
        paginas = {'mocidade': 'webiel:mocidade', 'adolescentes': 'webiel:adolescentes', 'devem': 'webiel:devem',
                   'senhoras': 'webiel:senhoras', 'homens': 'webiel:homens', 'musica': 'webiel:musica'}
        for chave in DEPARTAMENTOS:
            r = self.client.post('/conteudo/actividades/%s/' % chave, {
                'atividade': 'Vigília %s' % chave, 'dataAtividade': '2027-01-10', 'horario': '18:30',
                'local': 'Templo Central', 'presidente': 'Irmã Ana', 'descricao': 'Linha 1\n<script>x</script>'})
            self.assertEqual(r.status_code, 302, chave)
            pagina = self.client.get(reverse(paginas[chave]))
            self.assertContains(pagina, 'Vigília %s' % chave)
            self.assertNotContains(pagina, '<script>x</script>')  # descrição escapada

    def test_editar_e_apagar_actividade(self):
        from .models import Homens
        self.client.post('/conteudo/actividades/homens/', {'atividade': 'A', 'dataAtividade': '2027-01-10', 'horario': '10:00',
                                                          'local': 'L', 'presidente': 'P', 'descricao': 'D'})
        a = Homens.objects.get()
        self.assertContains(self.client.get('/conteudo/actividades/homens/%d/editar/' % a.pk), 'Guardar alterações')
        self.client.post('/conteudo/actividades/homens/%d/editar/' % a.pk, {'atividade': 'B', 'dataAtividade': '2027-01-11',
                                                                           'horario': '10:00', 'local': 'L', 'presidente': 'P', 'descricao': 'D'})
        self.assertEqual(Homens.objects.get().atividade, 'B')
        self.client.post('/conteudo/actividades/homens/%d/apagar/' % a.pk)
        self.assertEqual(Homens.objects.count(), 0)
        self.assertEqual(self.client.get('/conteudo/actividades/nada/').status_code, 404)

    def test_paginas_do_painel_e_acesso(self):
        for url in ('/conteudo/', '/conteudo/transmissao/', '/conteudo/actividades/mocidade/'):
            r = self.client.get(url)
            self.assertContains(r, 'pn-burger')
            self.assertContains(r, 'Transmissão em Direto')   # menu "Site"
        self.assertContains(self.client.get('/dashboard/'), 'Conteúdo do Site')
        self.client.logout()
        for url in ('/conteudo/', '/conteudo/transmissao/', '/conteudo/actividades/mocidade/'):
            self.assertEqual(self.client.get(url).status_code, 302)
        self.assertEqual(self.client.post('/conteudo/transmissao/1/apagar/').status_code, 302)
