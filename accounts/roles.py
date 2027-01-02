from django.contrib.auth.management import create_permissions
from django.contrib.auth.models import Group, Permission

ROLE_STUDENT = 'Student'
ROLE_TEACHER = 'Teacher'
ROLE_ADMIN = 'Admin'

ROLE_GROUPS = {
    ROLE_STUDENT: 'Учні',
    ROLE_TEACHER: 'Вчителі',
    ROLE_ADMIN: 'Адміни',
}

STUDENT_PERMISSIONS = {
    'can_view_lesson',
    'can_view_grades',
    'can_view_students',
    'can_view_teachers',
}

TEACHER_PERMISSIONS = {
    'can_view_lesson',
    'can_view_grades',
    'can_view_students',
    'can_view_teachers',
    'can_edit_lesson',
    'can_edit_grades',
    'can_delete_lesson',
    'can_delete_grades',
    'can_add_lesson',
    'can_add_grades',
}

ADMIN_PERMISSIONS = {
    'can_view_lesson',
    'can_view_grades',
    'can_view_students',
    'can_view_teachers',
    'can_edit_lesson',
    'can_edit_grades',
    'can_edit_students',
    'can_edit_teachers',
    'can_delete_lesson',
    'can_delete_grades',
    'can_delete_students',
    'can_delete_teachers',
    'can_add_lesson',
    'can_add_grades',
    'can_add_students',
    'can_add_teachers',
}

ROLE_PERMISSIONS = {
    ROLE_STUDENT: STUDENT_PERMISSIONS,
    ROLE_TEACHER: TEACHER_PERMISSIONS,
    ROLE_ADMIN: ADMIN_PERMISSIONS,
}

def get_user_role(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return ROLE_ADMIN
    group_names = set(user.groups.values_list('name', flat=True))
    for role in (ROLE_ADMIN, ROLE_TEACHER, ROLE_STUDENT):
        if ROLE_GROUPS[role] in group_names:
            return role
    return None


def sync_roles(sender=None, **kwargs):
    """Після міграцій створює групи й призначає їм права з ROLE_PERMISSIONS."""
    if sender is None or sender.name != 'main':
        return

    # права main створюються теж у post_migrate, тож гарантуємо, що вони вже є
    create_permissions(sender, verbosity=0)

    for role, codenames in ROLE_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=ROLE_GROUPS[role])
        perms = Permission.objects.filter(
            content_type__app_label='main',
            codename__in=codenames,
        )
        group.permissions.set(perms)