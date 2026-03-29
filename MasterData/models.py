import uuid
from django.db import models
from django.utils import timezone


class BaseModel(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey(
        "Authentication.User", on_delete=models.SET_NULL, null=True
    )

    class Meta:
        abstract = True


class Currency(BaseModel):
    name = models.CharField(max_length=20)
    prefix = models.CharField(max_length=3)

    class Meta:
        managed = False
        db_table = "MasterData_currency"

    def __str__(self):
        return self.name


class CheckLimit(BaseModel):
    distributor = models.ForeignKey('Authentication.User', on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="check_limit_distributor")
    msisdn = models.CharField(max_length=13)


class TfeSvErrorcodes(BaseModel):
    response_code = models.CharField(max_length=2)
    discription = models.TextField()


class MovieStarProducts(models.Model):
    skuId = models.CharField(max_length=32)
    price = models.FloatField(default=0.0)
    currency = models.ForeignKey(Currency, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return f"{self.skuId} {self.price} {self.currency.prefix}"


class WebhookLog(models.Model):
    mchId = models.BigIntegerField(null=True, blank=True)
    appId = models.CharField(max_length=255, blank=True, null=True)
    orderId = models.CharField(max_length=255, blank=True, null=True)
    mchOrderNo = models.CharField(max_length=255, blank=True, null=True)
    channelOrderNo = models.CharField(max_length=255, blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    income = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.IntegerField()
    successTime = models.DateTimeField(blank=True, null=True)
    reference = models.CharField(max_length=255, blank=True, null=True)
    identifier = models.CharField(max_length=255, blank=True, null=True)
    nonceStr = models.CharField(max_length=255, blank=True, null=True)
    sign = models.CharField(max_length=255)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Webhook Log {self.mchId} - Status {self.status}"
