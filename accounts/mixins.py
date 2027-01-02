from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied

class ModeratorRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.groups.filter(name='модератори').exists()

    def handle_no_permission(self):
        if self.raise_exception:
            raise PermissionDenied("У вас немає дозволу на доступ до цієї сторінки.")
        return super().handle_no_permission()


class AdminsRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.groups.filter(name='адміністратори').exists()

    def handle_no_permission(self):
        if self.raise_exception:
            raise PermissionDenied("У вас немає дозволу на доступ до цієї сторінки.")
        return super().handle_no_permission()