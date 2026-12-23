from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


# админ клуба: суперпользователь или роль admin
def is_club_admin(user):
    return user.is_authenticated and (user.is_superuser or user.role_user == 'admin')


# доступ только для админа клуба
class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return is_club_admin(self.request.user)
