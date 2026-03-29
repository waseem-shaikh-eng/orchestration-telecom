from .models import Balance, ExchangeRate, Wallet, WalletCurrency
from rest_framework import serializers
from Authentication.models import User
from Authentication.Serializer import UserSerializer


class BalanceSerializers(serializers.ModelSerializer):
    name = serializers.SlugRelatedField(slug_field='uid', queryset=User.objects.all())

    class Meta:
        model = Balance
        fields = '__all__'


class GetBalanceSerializers(serializers.ModelSerializer):
    name = UserSerializer()

    class Meta:
        model = Balance
        exclude = ['id']


class GetExchangeRateSerializers(serializers.ModelSerializer):
    amt = serializers.FloatField(default=0.0)

    class Meta:
        model = ExchangeRate
        fields = ['fcn', 'tcn', 'amt']


class WalletValueSerializers(serializers.ModelSerializer):
    class Meta:
        model = WalletCurrency
        exclude = ['id', 'created_at', 'created_by', 'wallet_id']


class WalletSerializers(serializers.ModelSerializer):
    wallets = WalletValueSerializers(many=True, read_only=True)

    class Meta:
        model = Wallet
        fields = ['wallets']
