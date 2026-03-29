from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.exceptions import PermissionDenied, NotAuthenticated
from rest_framework.permissions import BasePermission
import logging

logger = logging.getLogger("authentication")


class JwtCustomAuthentication(JWTAuthentication):

    def authenticate(self, request):
        user_auth_tuple = super().authenticate(request)
        add = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR'))
        logger.info(f"IP we have recieved {add}")
        if user_auth_tuple is None:
            return
        (user, token) = user_auth_tuple
        if user.user_type != 1:
            if user.dwip == add or user.pwip == add or user.sdwip == add or user.spwip == add:
                pass
            else:
                logger.error(f" IP we found from request {add}")
                raise PermissionDenied({'message': f'Permission Denied {add}'})

        return (user, token)


class IsAuthenticated(BasePermission):
    """
    Allows access only to authenticated users.
    """

    def has_permission(self, request, view):
        if request.user.is_anonymous:
            raise NotAuthenticated("Please! Login")
        if request.user.user_type != 1:
            raise PermissionDenied("You are not authorized")
        return bool(request.user and request.user.is_authenticated)
