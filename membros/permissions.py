GRUPO_ADMIN = "IEL - Administração"
GRUPO_SECRETARIA = "IEL - Secretaria de Membros"


def _grupos(user, *nomes):
    return user.groups.filter(name__in=nomes).exists()


def e_admin(user):
    return user.is_superuser or user.is_staff or _grupos(user, GRUPO_ADMIN) or user.has_perm("membros.aprovar_membro")


def e_equipa(user):
    """Administração ou secretaria."""
    return e_admin(user) or _grupos(user, GRUPO_SECRETARIA)


def pode_ver(user):
    return e_equipa(user) or user.has_perm("membros.view_membro")


def pode_criar(user):
    return e_equipa(user) or user.has_perm("membros.add_membro")


def pode_gerir(user):
    return e_equipa(user) or user.has_perm("membros.change_membro")


def pode_aprovar(user):
    return e_admin(user)
