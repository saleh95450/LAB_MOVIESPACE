from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def is_movie_admin(user):
    return bool(user.is_authenticated and user.is_active and (user.is_staff or user.is_superuser))


def can_moderate_reviews(user):
    return bool(user.is_authenticated and user.is_active and
                (is_movie_admin(user) or user.has_perm("movies.delete_review")))


def has_catalog_permission(user, permission):
    return bool(user.is_authenticated and user.is_active and
                (is_movie_admin(user) or user.has_perm(permission)))


def catalog_permission_required(app_label, model, action=None):
    """Check each CRUD action independently, including direct POST requests."""
    def decorator(view):
        @login_required
        @wraps(view)
        def protected(request, *args, **kwargs):
            operation = action or ("change" if kwargs.get("pk") is not None else "add")
            if not has_catalog_permission(request.user, f"{app_label}.{operation}_{model}"):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return protected
    return decorator


def movie_admin_required(view):
    """Redirect visitors to login and reject signed-in non-admins on the server."""
    @login_required
    @wraps(view)
    def protected(request, *args, **kwargs):
        if not is_movie_admin(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return protected
