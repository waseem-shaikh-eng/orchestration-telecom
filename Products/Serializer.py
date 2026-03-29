from rest_framework import serializers

from MasterData.models import Currency
from .models import Product, AltanProduct
from Authentication.models import User


class GetProductSerializer(serializers.ModelSerializer):
    vn = serializers.SlugRelatedField(
        slug_field="full_name", queryset=User.objects.all()
    )

    amt = serializers.FloatField(source='price')
    crn = serializers.SlugRelatedField(
        slug_field="prefix",  # Assuming the Currency model has a "prefix" field
        queryset=Currency.objects.all(),
        allow_null=True,
        required=False
    )

    class Meta:
        model = Product
        exclude = ["id", "created_at", "created_by", "uid", "alias_name", "bundle_fee"]


class AltanProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = AltanProduct
        fields = "__all__"
