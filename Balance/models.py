from django.db import models
import uuid
from django.utils import timezone


class BaseModel(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey("Authentication.User", on_delete=models.CASCADE, null=True)

    class Meta:
        abstract = True


USER_TYPE = (
    (1, 'Admin'),
    (2, 'Vendor'),
    (3, 'Distributor'),
)


class Balance(BaseModel):
    ut = models.IntegerField(choices=USER_TYPE)
    name = models.ForeignKey(to="Authentication.User", verbose_name="Distributor_id",
                             on_delete=models.CASCADE, null=True, related_name="user_balance")
    CN = models.CharField(max_length=3, verbose_name="currency name")
    Date = models.DateField()
    TA = models.IntegerField(blank=True, verbose_name='Transaction Amount', default=0)
    BN = models.CharField(max_length=32, verbose_name='Bank Name')

    class Meta:
        managed = False
        db_table = "Balance_balance"


class ExchangeRate(BaseModel):
    amt = models.FloatField(verbose_name="Amount", null=True, default=1)
    fcn = models.CharField(max_length=20, verbose_name="From currency name", null=True)
    tcn = models.CharField(max_length=20, verbose_name="To currency name", null=True)
    tcr = models.FloatField(verbose_name="To currency rate", null=True)

    class Meta:
        managed = False
        db_table = "Balance_exchangerate"


class Wallet(BaseModel):
    wallet_id = models.CharField(verbose_name="Wallet_id", blank=True, null=True)
    user_id = models.ForeignKey(to="Authentication.User", verbose_name="Distributor_id",
                                on_delete=models.CASCADE, null=True, related_name="user_wallet")
    wallet_name = models.CharField(max_length=50, default="COMMISSION")

    class Meta:
        managed = False
        db_table = "Balance_wallet"

    def __str__(self):
        return f"{self.wallet_id} by {self.user_id} - {self.wallet_name}"


class WalletCurrency(models.Model):
    wallet_id = models.ForeignKey(Wallet, on_delete=models.CASCADE, null=True, related_name="wallets")
    currency = models.CharField(verbose_name="Currency", blank=True, null=True)
    amount = models.FloatField(verbose_name="Amount", blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey("Authentication.User", on_delete=models.CASCADE, null=True)

    class Meta:
        managed = False
        db_table = "Balance_walletcurrency"


class KhataBook(BaseModel):
    opening_balance = models.FloatField(default=0)
    closing_balance = models.FloatField(default=0)
    currency = models.CharField(max_length=3)
    distributor = models.ForeignKey("Authentication.User", on_delete=models.CASCADE, related_name='matchbook')


class BundleFee(BaseModel):
    fee = models.FloatField(verbose_name="Bundle Fee")
    trans_id = models.CharField(max_length=50, verbose_name='Transaction Id', blank=True)
    product_crn = models.CharField(max_length=20, verbose_name='Product Currency', blank=True)
