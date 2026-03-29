from rest_framework.response import Response
from rest_framework.views import APIView

from .Serializer import *
from rest_framework_simplejwt.views import TokenObtainPairView
from Authentication.models import setExpiryDateTimeForOTP


def GenerateOTP(user):
    res_mobile = random.randint(100000, 999999)
    res_email = random.randint(100000, 999999)
    user.phone_otp = res_mobile
    user.email_otp = res_email
    user.expiry_phone_otp = setExpiryDateTimeForOTP()
    user.expiry_email_otp = setExpiryDateTimeForOTP()
    user.save()
    return {"mobile": res_mobile, "email": res_email}


class Login(TokenObtainPairView):
    serializer_class = TokenAuthenticationSerializer


class DistributionLogin(TokenObtainPairView):
    serializer_class = DistributionAuthenticationSerializer


class VerifyToken(APIView):
    # authentication_classes = [JwtCustomAuthentication]
    # permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        data = JavaDistributorsSerializer(instance=user).data  # create this serializer on field requirement
        return Response({**data}, status=200)
