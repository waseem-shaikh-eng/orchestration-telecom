from rest_framework import serializers
from .models import Currency, CheckLimit


class CurrencySerializer(serializers.ModelSerializer):
    def to_internal_value(self, data):
        data["prefix"] = data["prefix"].upper()
        return super().to_internal_value(data)

    class Meta:
        model = Currency
        exclude = ["created_at", "created_by"]


class CheckLimitSerializer(serializers.ModelSerializer):
    class Meta:
        model = CheckLimit
        fields = "__all__"
