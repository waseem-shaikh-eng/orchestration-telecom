from django.conf import settings
from django.utils import timezone

from .models import Transaction, TransactionAPI, TransactionMxn
from rest_framework import serializers
from Authentication.models import User


class GetTransactionStatusSerializer(serializers.ModelSerializer):
    status = serializers.CharField(read_only=True, source="get_status")

    class Meta:
        model = Transaction
        fields = [
            "msisdn",
            "trans_id",
            "ven_transid",
            "status",
            "created_at",
            "response_code",
            "response_message",
            "vendor_response_msg",
            "vendor_response_code",
        ]


class GetTransactionMxnStatusSerializer(serializers.ModelSerializer):
    status = serializers.CharField(read_only=True, source="get_status")

    class Meta:
        model = TransactionMxn
        fields = [
            "msisdn",
            "trans_id",
            "ven_transid",
            "status",
            "created_at",
            "response_code",
            "response_message",
            "vendor_response_msg",
            "vendor_response_code",
        ]


class TransactionSerializer(serializers.ModelSerializer):
    trans_id = serializers.CharField(max_length=250, read_only=True)
    productId = serializers.CharField(source="pid")
    targetMSISDN = serializers.CharField(
        max_length=13, source="msisdn", write_only=True
    )
    skuID = serializers.CharField(
        max_length=255, source="sid", write_only=True, allow_blank=True
    )
    currency = serializers.CharField(max_length=3, source="crn")
    Amount = serializers.FloatField(default=0.0, source="amt")
    service = serializers.IntegerField(source="st")
    country = serializers.CharField(
        max_length=32, source="cuy", write_only=True, allow_blank=True
    )
    operator = serializers.CharField(max_length=32, source="opr", write_only=True)
    status = serializers.CharField(read_only=True, source="get_status")

    def to_internal_value(self, data):
        data["currency"] = data["currency"].upper()
        return super().to_internal_value(data)

    def create(self, validated_data):
        vendor = validated_data.get("vendor")
        if vendor and hasattr(vendor, 'parent_vendor'):  # Ensure parent_vendor exists
            validated_data["super_vendor"] = vendor.parent_vendor  # DB me set kar rahe hain
        return super().create(validated_data)

    class Meta:
        model = Transaction
        fields = [
            "uid",
            "targetMSISDN",
            "skuID",
            "Amount",
            "productId",
            "currency",
            "service",
            "trans_id",
            "country",
            "operator",
            "status",
            "created_at",
            "ven_transid",
            "response_code",
            "response_message",
            "distributor",
            "vendor",
            "vendor_response_msg",
            "vendor_response_code",
            "dist_transid",
            "ended_at",
        ]
        extra_kwargs = {
            "distributor": {"write_only": True},
            "vendor": {"write_only": True},
            "super_vendor": {"write_only": True}
        }


class TransactionCustomSerializer(serializers.ModelSerializer):
    trans_id = serializers.CharField(max_length=250, read_only=True)
    productId = serializers.CharField(source="pid")
    targetMSISDN = serializers.CharField(
        max_length=13, source="msisdn", write_only=True
    )
    skuID = serializers.CharField(
        max_length=255, source="sid", write_only=True, allow_blank=True
    )
    Amount = serializers.FloatField(default=0.0, source="amt")
    service = serializers.IntegerField(source="st")
    status = serializers.CharField(read_only=True, source="get_status")

    def create(self, validated_data):
        vendor = validated_data.get("vendor")
        if vendor and hasattr(vendor, 'parent_vendor'):  # Ensure parent_vendor exists
            validated_data["super_vendor"] = vendor.parent_vendor  # DB me set kar rahe hain
        return super().create(validated_data)

    class Meta:
        model = TransactionMxn
        fields = [
            "uid",
            "targetMSISDN",
            "skuID",
            "Amount",
            "productId",
            "service",
            "trans_id",
            "status",
            "created_at",
            "ven_transid",
            "response_code",
            "response_message",
            "distributor",
            "vendor",
            "vendor_response_msg",
            "vendor_response_code",
            "dist_transid",
            "ended_at",
        ]
        extra_kwargs = {
            "distributor": {"write_only": True},
            "vendor": {"write_only": True},
            "super_vendor": {"write_only": True}
        }


class TransactionAPISerializer(serializers.ModelSerializer):
    class Meta:
        model = TransactionAPI
        fields = "__all__"


class TransactionReportSerializer(serializers.ModelSerializer):
    vendor = serializers.SlugRelatedField(
        slug_field="full_name", queryset=User.objects.all()
    )
    distributor = serializers.SlugRelatedField(
        slug_field="full_name", queryset=User.objects.all()
    )

    class Meta:
        model = Transaction
        exclude = ["sid", "response", "daam", "vaam"]
