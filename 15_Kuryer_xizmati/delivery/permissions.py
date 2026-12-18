from rest_framework.permissions import SAFE_METHODS, BasePermission


def has_role(user, role):
    return bool(user and user.is_authenticated and (user.is_staff or user.role == role))


class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or bool(request.user and request.user.is_staff)


class IsClient(BasePermission):
    message = "Posilkani faqat mijoz jo'natadi."

    def has_permission(self, request, view):
        return has_role(request.user, "client")


class IsCourier(BasePermission):
    message = "Bu amal faqat kuryer uchun."

    def has_permission(self, request, view):
        return has_role(request.user, "courier")
