from django.db import models
from django.utils import timezone
import uuid
from django.utils.translation import gettext_lazy as _


class BaseModel(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey("Authentication.User", on_delete=models.SET_NULL, null=True)

    class Meta:
        abstract = True


PRODUCT_TYPE = [
    (1, 'Plan(Bundle)'),
    (2, 'TopUp'),
]

PRODUCT_CATEGORY = [
    ('N', 'Normal Product'),
    ('A', 'Altan Product'),
]


class AltanProduct(BaseModel):
    name = models.CharField(max_length=32, blank=True, null=True)

    def __str__(self):
        return f"{self.name}"


class Product(BaseModel):
    vn = models.ForeignKey('Authentication.User', on_delete=models.CASCADE, related_name='pvendor')
    pt = models.IntegerField(choices=PRODUCT_TYPE)
    amt = models.FloatField(blank=True, verbose_name='amount', default=0)
    gb = models.FloatField(blank=True, verbose_name='gb data', default=0)
    dp = models.IntegerField(blank=True, verbose_name='days plan', default=0)
    nos = models.IntegerField(blank=True, verbose_name='number of sms', default=0)
    ic = models.IntegerField(blank=True, verbose_name='Incoming Call', default=0)
    oc = models.IntegerField(blank=True, verbose_name='Outgoing Call', default=0)
    eso = models.IntegerField(blank=True, verbose_name='english special offer', default=0)
    Skuid = models.CharField(max_length=32, verbose_name='Skuid', blank=True)
    pdn = models.CharField(max_length=32, verbose_name='product denomination name', default=0)
    max_range = models.IntegerField(blank=True, verbose_name='max range', default=0)
    min_range = models.IntegerField(blank=True, verbose_name='min range', default=0)
    crn = models.ForeignKey('MasterData.Currency', verbose_name=_("Product Currency"), on_delete=models.SET_NULL,
                            null=True,
                            blank=True, related_name='vpcrn')
    product = models.CharField(max_length=10, blank=True, null=True)
    product_category = models.CharField(verbose_name="Product Category", null=True, blank=True,
                                        choices=PRODUCT_CATEGORY, default="N")
    alias_name = models.CharField(max_length=100, blank=True)
    bundle_fee = models.FloatField(blank=True, verbose_name="Bundle Fee", default=0)
    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return self.pdn

    def price(self):
        return (self.amt + self.bundle_fee)


class TopUpDisplayAmount(BaseModel):
    tu = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='top_up_display_amount')
    da = models.IntegerField(blank=True, verbose_name='display amount', default=0)
    tdn = models.CharField(max_length=32, verbose_name='Top Up Denomination Name', default=0)


class PC(BaseModel):
    did = models.ForeignKey("Authentication.User", on_delete=models.CASCADE, related_name='distd', null=True)
    vid = models.ForeignKey("Authentication.User", on_delete=models.CASCADE, related_name='vid', null=True)
    svid = models.ForeignKey("Authentication.User", on_delete=models.CASCADE, related_name='svid', null=True,
                             blank=True)
    pid = models.ForeignKey(to=Product, on_delete=models.SET_NULL, null=True, related_name='pid')
    cmn = models.FloatField(blank=True, verbose_name='commission', default=0)
    fm = models.FloatField(verbose_name="FX Margin", blank=True, null=True, default=1)
    tx = models.FloatField(blank=True, verbose_name='Tax', default=0)
    fr = models.FloatField(verbose_name="Fix Rate", null=True, blank=True)


class ProductBarcode(models.Model):
    user = models.ForeignKey("Authentication.User", on_delete=models.CASCADE, null=True)
    msisdn = models.CharField(max_length=13, verbose_name="MSISDN", null=True, blank=True)
    product = models.ForeignKey('Product', on_delete=models.CASCADE)
    skuid = models.CharField(max_length=20, null=True, blank=True)
    amount = models.FloatField()
    adjusted_amount = models.FloatField()
    barcode_url = models.URLField(max_length=1000, null=True, blank=True)
    mch_order_no = models.CharField(max_length=50, unique=True)
    order_id = models.CharField(max_length=50, null=True, blank=True)
    reference = models.CharField(max_length=50, null=True, blank=True)
    pt = models.IntegerField(choices=PRODUCT_TYPE)
    request_body = models.TextField(null=True, blank=True, verbose_name="Request Body")
    response_body = models.TextField(null=True, blank=True, verbose_name="Response Body")
    created_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Product Barcode"
        verbose_name_plural = "Product Barcodes"

    def __str__(self):
        return f"{self.product.Skuid} - {self.mch_order_no}"
