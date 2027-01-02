
ROLE_USER = "користувачі"
ROLE_MODERATOR = "модератори"
ROLE_ADMIN = "адміністратори"

USER_PERMISSIONS = [
    'forum.view_forum',
    'forum.add_comment',
]

MODERATOR_PERMISSIONS = USER_PERMISSIONS + [
    'forum.change_comment',
    'forum.delete_comment',
]

ADMIN_PERMISSIONS = MODERATOR_PERMISSIONS + [
    'forum.add_topic',
    'forum.change_topic',
    'forum.delete_topic',
]


ROLE_PERMISSIONS = {
    ROLE_USER: USER_PERMISSIONS,
    ROLE_MODERATOR: MODERATOR_PERMISSIONS,
    ROLE_ADMIN: ADMIN_PERMISSIONS,
}


def sync_roles(sender, **kwargs):
    from django.contrib.auth.models import Group, Permission

    for role_name, perm_list in ROLE_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=role_name)
        if not perm_list:
            group.permissions.clear()
            continue

        query = Q()
        for perm in perm_list:
            app_label, codename = perm.split(".")
            query |= Q(content_type__app_label=app_label, codename=codename)

        group.permissions.set(Permission.objects.filter(query))