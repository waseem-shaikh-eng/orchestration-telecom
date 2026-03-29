from rest_framework.response import Response
from rest_framework.status import HTTP_200_OK
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import IsAuthenticated as AuthorisedBalance
from .Serializer import *
from .models import ExchangeRate, Wallet
from DistributorAPI.helper import exchange_rate_date
from django.conf import settings


class WalletAPIView(ModelViewSet):
    queryset = Wallet.objects.all()
    serializer_class = WalletSerializers
    permission_classes = [AuthorisedBalance]
    http_method_names = ['get']

    def get_queryset(self):
        if self.request.user.is_superuser:
            return self.queryset.filter(wallet_id=self.request.user.user_uid)
        return self.queryset.filter(wallet_id=self.request.user.user_uid, user_id=self.request.user)


class ConvertCurrency(APIView):
    queryset = ExchangeRate.objects.all()
    permission_classes = [AuthorisedBalance]

    def post(self, request):
        from_crn = request.data['from']
        to_crn = request.data['to']
        amt = 0
        f_crn = False
        t_crn = False
        for crn in request.user.dcrn.all():
            if crn.prefix == from_crn:
                f_crn = True
            if crn.prefix == to_crn:
                t_crn = True
        td = exchange_rate_date()
        amount = self.queryset.filter(fcn=from_crn, tcn=to_crn, **td).last()
        if amount:
            if f_crn:
                amt = amount.tcr - (amount.tcr * settings.FX_MARGIN)
            elif t_crn:
                amt = amount.tcr + (amount.tcr * settings.FX_MARGIN)
        return Response({'amount': amt}, status=HTTP_200_OK)
