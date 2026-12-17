from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from membros.models import Membro, IgrejaLocal, Pedido

class Command(BaseCommand):
    help = "Cria os grupos e permissões recomendados para a Ficha de Membros da IEL."

    def handle(self, *args, **options):
        ct_m = ContentType.objects.get_for_model(Membro)
        ct_i = ContentType.objects.get_for_model(IgrejaLocal)
        perms_m = Permission.objects.filter(content_type=ct_m)
        perms_i = Permission.objects.filter(content_type=ct_i)
        admin, _ = Group.objects.get_or_create(name="IEL - Administração")
        admin.permissions.set(list(perms_m) + list(perms_i))
        secretaria, _ = Group.objects.get_or_create(name="IEL - Secretaria de Membros")
        secretaria.permissions.set(list(Permission.objects.filter(content_type=ct_m, codename__in=["view_membro", "add_membro", "change_membro"])) + list(Permission.objects.filter(content_type=ct_i, codename__in=["view_igrejalocal", "add_igrejalocal", "change_igrejalocal"])))
        ct_p = ContentType.objects.get_for_model(Pedido)
        admin.permissions.add(*Permission.objects.filter(content_type=ct_p))
        secretaria.permissions.add(*Permission.objects.filter(content_type=ct_p, codename__in=["view_pedido", "change_pedido"]))
        self.stdout.write(self.style.SUCCESS("Grupos IEL - Administração e IEL - Secretaria de Membros configurados."))
