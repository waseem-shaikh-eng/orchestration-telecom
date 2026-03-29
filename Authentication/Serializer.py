from rest_framework import serializers
from .models import *
from .models import User
from rest_framework import exceptions
from rest_framework.exceptions import *
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from .utils import generate_token
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, PasswordField
from django.contrib.auth.models import update_last_login
from rest_framework_simplejwt.settings import api_settings


def user_message(user):
    message = {
        'user': user.full_name,
        'uid': urlsafe_base64_encode(force_bytes(user.pk)),
        'token': generate_token.make_token(user),
        'site_name': 'MobileTopUp',
    }
    return message


class UserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(max_length=12, read_only=True)

    class Meta:
        model = User
        fields = ['uid', 'username', 'first_name', 'last_name', 'email', 'country_code', 'mobile', 'role']


class JavaDistributorsSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            'id', 'uid', 'username', 'first_name', 'last_name', 'email', 'cp', 'mobile', 'dcrn',
            'daily_limit', 'weekly_limit', 'monthly_limit')


class TokenAuthenticationSerializer(TokenObtainPairSerializer):
    code_token = serializers.CharField(max_length=255)
    code = serializers.IntegerField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[self.username_field] = serializers.CharField(required=False)
        self.fields["password"] = PasswordField(required=False)

    def validate(self, attrs):
        uidb64, token = attrs.get('code_token').split("/")
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
            if user.phone_otp == attrs.get('code'):
                if user.expiryDate <= timezone.now():
                    error_name = "Invalid OTP"
                    error_message = "One Time Password has expired"
                    raise exceptions.AuthenticationFailed(error_message, error_name)
                else:
                    user.is_phone_verified = True
                    user.is_active = True
                    user.save()
            else:
                error_name = "Invalid OTP"
                error_message = "The one time password you have Entered is not Correct Please Enter the Correct One " \
                                "Time Password"
                raise exceptions.AuthenticationFailed(error_message, error_name)
        except(TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None
        if user is not None and generate_token.check_token(user, token):
            data = dict()
            refresh = self.get_token(user)
            data["refreshToken"] = str(refresh)
            data["accessToken"] = str(refresh.access_token)
            data['user'] = UserSerializer(user).data
            return data
        else:
            raise ValidationError({"token": "token has expired"})


class DistributionAuthenticationSerializer(TokenObtainPairSerializer):
    dist_api = serializers.CharField(max_length=255)
    user_uid = serializers.CharField(max_length=50)

    def validate(self, attrs):
        data = super().validate(attrs)
        request = self.context.get('request')
        add = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR'))

        if self.user.dwip == add or self.user.pwip == add or self.user.sdwip == add or self.user.spwip == add:
            pass
        else:
            raise PermissionDenied({'message': f'Permission Denied from IP: {add}'})

        if self.user.user_type not in [3, 4] or self.user.user_uid != attrs.get('user_uid') or self.user.dist_api != attrs.get('dist_api'):
            raise PermissionDenied({'message': 'You are not authorized to login'})

        # Generate token
        refresh = self.get_token(self.user)
        access = refresh.access_token

        # Store tokens in user model
        self.user.latest_refresh_token = str(refresh)
        self.user.latest_access_token = str(access)
        self.user.save(update_fields=['latest_refresh_token', 'latest_access_token'])

        data["access"] = str(access)
        data["refresh"] = str(refresh)
        del data['refresh']

        if api_settings.UPDATE_LAST_LOGIN:
            update_last_login(None, self.user)

        return data


# class DistributionAuthenticationSerializer(TokenObtainPairSerializer):
#     dist_api = serializers.CharField(max_length=255)
#     user_uid = serializers.CharField(max_length=50)
#
#     def validate(self, attrs):
#         data = super().validate(attrs)
#         add = self.context.get('request').META.get("REMOTE_ADDR")
#
#         # Assigning the address to self.user.dwip
#         if self.user.dwip != add:
#             self.user.dwip = add
#             self.user.save(update_fields=['dwip'])  # Save to database
#
#         # Checking if the address matches any of the allowed IPs
#         if add not in [self.user.dwip, self.user.pwip, self.user.sdwip, self.user.spwip]:
#             raise PermissionDenied({'message': 'Permission Denied'})
#
#         # User authentication validation
#         if self.user.user_type not in [3, 4] or self.user.user_uid != attrs.get('user_uid') or self.user.dist_api != attrs.get('dist_api'):
#             raise PermissionDenied({'message': 'You are not authorized to login'})
#
#         refresh = self.get_token(self.user)
#
#         data["refresh"] = str(refresh)
#         data["access"] = str(refresh.access_token)
#         del data['refresh']
#
#         if api_settings.UPDATE_LAST_LOGIN:
#             update_last_login(None, self.user)
#
#         return data
