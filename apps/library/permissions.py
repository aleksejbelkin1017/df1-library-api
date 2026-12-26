from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsAdminOrReadOnly(BasePermission):
    """
    Read-only запросы (GET, HEAD, OPTIONS) разрешены всем.
    Изменения (POST, PUT, PATCH, DELETE) — только администраторам (is_staff=True).
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)
