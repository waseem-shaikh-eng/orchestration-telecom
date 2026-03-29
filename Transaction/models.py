import uuid
from django.db import models
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
import re as regex
from django.utils import timezone


class BaseModel(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey(
        "Authentication.User", on_delete=models.CASCADE, null=True
    )

    class Meta:
        abstract = True


# Create your models here.
Service_Type = [(1, "Plan(Bundle)"), (2, "TopUp")]

Status = [("S", "success"), ("F", "fail")]


class TransactionAPI(BaseModel):
    operator = models.CharField(max_length=32, blank=True)
    body = models.TextField(blank=True)
    request_body = models.JSONField(blank=True, null=True)
    production_url = models.URLField(blank=True)
    development_url = models.URLField(blank=True)
    token = models.TextField(blank=True)
    token_credential = models.TextField(blank=True)
    login_url = models.CharField(max_length=255, blank=True)
    requests_url = models.CharField(max_length=255, blank=True)
    login_body = models.TextField(blank=True)

    class Meta:
        managed = False
        db_table = "Transaction_transactionapi"

    def __str__(self):
        return self.operator


class Transaction(BaseModel):
    trans_id = models.CharField(
        max_length=250, verbose_name="Transaction Id", blank=True
    )
    distributor = models.ForeignKey(
        "Authentication.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tx_distributor",
    )
    vendor = models.ForeignKey(
        "Authentication.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tx_vendor",
    )
    super_vendor = models.ForeignKey('Authentication.User', on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name="tx_super_vendor")
    client_transid = models.CharField(
        verbose_name="Client transaction id", blank=True, null=True
    )
    dist_transid = models.CharField(
        verbose_name="Distributor transaction id", blank=True, null=True
    )
    ven_transid = models.CharField(
        verbose_name="Send VendorTransactionId", blank=True, null=True
    )
    telefonica_transid = models.CharField(
        verbose_name="Receive VendorTransactionId", blank=True, null=True
    )
    msisdn = models.CharField(max_length=13, verbose_name="MSISDN")
    opr = models.CharField(max_length=32, verbose_name="Operator", blank=True)
    cuy = models.CharField(max_length=32, verbose_name="Country", blank=True, null=True)
    crn = models.CharField(max_length=3, verbose_name="currency", null=True)
    st = models.IntegerField(choices=Service_Type, null=True)
    amt = models.FloatField(default=0.0, verbose_name="Amount", null=True)
    pid = models.CharField(
        max_length=50, verbose_name="Product id", blank=True, null=True
    )
    pcrn = models.CharField(
        max_length=3, verbose_name="Product Currency", blank=True, null=True
    )
    sid = models.CharField(max_length=255, verbose_name="Skuid", null=True)
    response = models.TextField(verbose_name="Response", blank=True, null=True)
    request_body = models.TextField(verbose_name="Request Body", blank=True, null=True)
    ra = models.FloatField(verbose_name="Receive Amount", blank=True, null=True)
    amt_mxn = models.FloatField(verbose_name="Amount in MXN", blank=True, null=True)
    uc = models.CharField(verbose_name="User Currency", blank=True, null=True)
    fm = models.FloatField(verbose_name="Fx Margin", blank=True, null=True)
    daam = models.CharField(
        verbose_name="Distributor amount after margin", blank=True, null=True
    )
    tx = models.FloatField(verbose_name="Tax", blank=True, null=True)
    cm = models.FloatField(verbose_name="Commission", blank=True, null=True)
    cr = models.FloatField(verbose_name="Conversion Rate", blank=True, null=True)
    vc = models.CharField(verbose_name="Vendor Currency", blank=True, null=True)
    ca = models.FloatField(verbose_name="Converted Amount", blank=True, null=True)
    vaam = models.CharField(
        verbose_name="Vendor amount after margin", blank=True, null=True
    )
    fmc = models.FloatField(
        verbose_name="Fx Margin after Conversion", blank=True, null=True
    )
    cmc = models.FloatField(
        verbose_name="Commission after Conversion", blank=True, null=True
    )
    txc = models.FloatField(verbose_name="Tax after margin", blank=True, null=True)
    acm = models.FloatField(verbose_name="Admin Commission", blank=True, null=True)
    status = models.CharField(verbose_name="Status", choices=Status, null=True)
    response_code = models.CharField(
        verbose_name="Response code", blank=True, null=True
    )
    response_message = models.TextField(
        verbose_name="Response message", blank=True, null=True
    )
    vendor_response_msg = models.TextField(
        verbose_name="Vendor Response message", blank=True, null=True
    )
    vendor_response_code = models.TextField(
        verbose_name="Vendor Response code", blank=True, null=True
    )
    vendor_response = models.TextField(verbose_name="Vendor Response code Altamira", blank=True, null=True)
    distributor_request = models.TextField(
        verbose_name="Distributor Request", blank=True
    )
    distributor_response = models.TextField(
        verbose_name="Distributor Response", blank=True
    )
    opening_balance = models.FloatField(blank=True, null=True)
    closing_balance = models.FloatField(blank=True, null=True)
    opening_balance_adm_wall = models.FloatField(blank=True, null=True,
                                                 verbose_name="Opening Balance for lat dist wallet")
    closing_balance_adm_wall = models.FloatField(blank=True, null=True,
                                                 verbose_name="Closing Balance for lat dist wallet")
    opening_balance_adm_cm = models.FloatField(blank=True, null=True,
                                               verbose_name="Opening Balance for admin commission")
    closing_balance_adm_cm = models.FloatField(blank=True, null=True,
                                               verbose_name="Closing Balance for admin commission")
    opening_balance_fx = models.FloatField(blank=True, null=True, verbose_name="Opening Balance for FX margin")
    closing_balance_fx = models.FloatField(blank=True, null=True, verbose_name="Closing Balance for FX margin")
    opening_balance_tx = models.FloatField(blank=True, null=True, verbose_name="Opening Balance for TX margin")
    closing_balance_tx = models.FloatField(blank=True, null=True, verbose_name="Closing Balance for TX margin")
    ended_at = models.DateTimeField(default=timezone.now)
    response_time = models.FloatField(default=0)
    dist_response_time = models.FloatField(default=0, null=True, blank=True, verbose_name="Distributor Response Time")
    actual_response_time = models.FloatField(default=0, null=True, blank=True,
                                             verbose_name="QuerySubscriber Response Time")
    tp_bn_time = models.FloatField(default=0, null=True, blank=True, verbose_name="TopUp / Bundle Response Time")
    webhook = models.BooleanField(default=False)
    effect_date = models.CharField(max_length=100, verbose_name="Effective Date", blank=True, null=True)

    def get_status(self):
        for i in Status:
            if i[0] == self.status:
                return i[1].upper()

    def to_dict(self):
        return {
            "trans_id": self.trans_id,
            "distributor": self.distributor.id,
            "vendor": self.vendor.id,
            "super_vendor": self.super_vendor.id if self.super_vendor else None,
            "client_transid": self.client_transid,
            "dist_transid": self.dist_transid,
            "ven_transid": self.ven_transid,
            "msisdn": self.msisdn,
            "opr": self.opr,
            "cuy": self.cuy,
            "crn": self.crn,
            "st": self.st,
            "amt": self.amt,
            "pid": self.pid,
            "pcrn": self.pcrn,
            "sid": self.sid,
            "response": self.response,
            "request_body": self.request_body,
            "ra": self.ra,
            "amt_mxn": self.amt_mxn,
            "uc": self.uc,
            "fm": self.fm,
            "daam": self.daam,
            "tx": self.tx,
            "cm": self.cm,
            "cr": self.cr,
            "vc": self.vc,
            "ca": self.ca,
            "vaam": self.vaam,
            "fmc": self.fmc,
            "cmc": self.cmc,
            "txc": self.txc,
            "acm": self.acm,
            "status": self.status,
            "response_code": self.response_code,
            "response_message": self.response_message,
            "vendor_response_msg": self.vendor_response_msg,
            "vendor_response_code": self.vendor_response_code,
            "vendor_response": self.vendor_response,
            "distributor_request": self.distributor_request,
            "distributor_response": self.distributor_response,
            "opening_balance": self.opening_balance,
            "closing_balance": self.closing_balance,
            "opening_balance_adm_wall": self.opening_balance_adm_wall,
            "closing_balance_adm_wall": self.closing_balance_adm_wall,
            "opening_balance_adm_cm": self.opening_balance_adm_cm,
            "closing_balance_adm_cm": self.closing_balance_adm_cm,
            "opening_balance_fx": self.opening_balance_fx,
            "closing_balance_fx": self.closing_balance_fx,
            "opening_balance_tx": self.opening_balance_tx,
            "closing_balance_tx": self.closing_balance_tx,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "response_time": self.response_time,
            "webhook": self.webhook,
            "effect_date": self.effect_date,
        }


@receiver(pre_save, sender=Transaction)
def createTransactionId(sender, instance, **kwargs):
    from Transaction.helper import generate_random_string
    if len(instance.trans_id) < 1:
            instance.trans_id = generate_random_string(10)


class TransactionMxn(BaseModel):
    trans_id = models.CharField(max_length=250, verbose_name='Transaction Id', blank=True)
    distributor = models.ForeignKey('Authentication.User', on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="tx1_distributor")
    vendor = models.ForeignKey('Authentication.User', on_delete=models.SET_NULL, null=True, blank=True,
                               related_name="tx1_vendor")
    super_vendor = models.ForeignKey('Authentication.User', on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name="tx1_super_vendor")
    dist_transid = models.CharField(verbose_name="Distributor transaction id", blank=True, null=True)
    ven_transid = models.CharField(verbose_name="Send VendorTransactionId", blank=True, null=True)
    telefonica_transid = models.CharField(verbose_name="Receive VendorTransactionId", blank=True, null=True)
    msisdn = models.CharField(max_length=13, verbose_name="MSISDN")
    opr = models.CharField(max_length=32, verbose_name="Operator", blank=True)
    crn = models.CharField(max_length=3, verbose_name="currency", null=True)
    st = models.IntegerField(choices=Service_Type, null=True)
    amt = models.FloatField(default=0.0, verbose_name="Amount", null=True)
    pid = models.CharField(max_length=50, verbose_name='Product id', blank=True, null=True)
    pcrn = models.CharField(max_length=3, verbose_name="Product Currency", blank=True, null=True)
    sid = models.CharField(max_length=255, verbose_name="Skuid", null=True)
    response = models.TextField(verbose_name="Response", blank=True, null=True)
    request_body = models.TextField(verbose_name="Request Body", blank=True, null=True)
    ra = models.FloatField(verbose_name="Receive Amount", blank=True, null=True)
    uc = models.CharField(verbose_name="User Currency", blank=True, null=True)
    status = models.CharField(verbose_name="Status", choices=Status, null=True)
    response_code = models.CharField(verbose_name="Response code", blank=True, null=True)
    response_message = models.TextField(verbose_name="Response message", blank=True, null=True)
    vendor_response_msg = models.TextField(verbose_name="Vendor Response message", blank=True, null=True)
    vendor_response_code = models.TextField(verbose_name="Vendor Response code", blank=True, null=True)
    vendor_response = models.TextField(verbose_name="Vendor Response code Altamira", blank=True, null=True)
    distributor_request = models.TextField(verbose_name="Distributor Request", blank=True)
    distributor_response = models.TextField(verbose_name="Distributor Response", blank=True)
    opening_balance = models.FloatField(blank=True, null=True)
    closing_balance = models.FloatField(blank=True, null=True)
    ended_at = models.DateTimeField(default=timezone.now)
    response_time = models.FloatField(default=0)
    is_calculation = models.IntegerField(default=0)

    def get_status(self):

        for i in Status:
            if i[0] == self.status:
                return i[1].upper()


@receiver(pre_save, sender=TransactionMxn)
def createTransactionId(sender, instance, **kwargs):
    from Transaction.helper import generate_random_string
    if len(instance.trans_id) < 1:
            instance.trans_id = generate_random_string(10)


class BlockedErrorResponse(BaseModel):
    error_codes = models.CharField(max_length=20)

    def __str__(self):
        return self.error_codes


class UnknownSubscriber(BaseModel):
    msisdn = models.CharField(max_length=13, verbose_name="MSISDN")
    vendor_response_msg = models.TextField(
        verbose_name="Vendor Response message", blank=True
    )
    vendor_response_code = models.TextField(
        verbose_name="Vendor Response code", blank=True
    )

    def __str__(self):
        return self.vendor_response_code
