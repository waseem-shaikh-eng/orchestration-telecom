import math
import time
from copy import deepcopy
from datetime import datetime, timedelta

from celery import shared_task
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.request import Request
from Authentication.models import User
from Balance.models import WalletCurrency, ExchangeRate
from DistributorAPI.Constant import *
from DistributorAPI.helper import exchange_rate_date, find_key_in_nested_object
from MasterData.models import MovieStarProducts, CheckLimit
from MasterData.views import currency_conversion
from Products.models import PC
from Transaction.Serializer import TransactionSerializer
from Transaction.Services import telephonicaRequest, TfeMxnRequest
from Transaction.helper import calculateAmount, convert_currency, update_error
from Transaction.models import Transaction, UnknownSubscriber
from rest_framework.exceptions import ValidationError
import logging

logger = logging.getLogger(__name__)


class FakeRequest:
    def __init__(self, user, data):
        self.user = user
        self.data = data or {}


def check_if_msisdn(msisdn, original):
    td = exchange_rate_date()
    try:
        data = UnknownSubscriber.objects.get(msisdn=msisdn, **td)
    except:
        return
    if data:
        original.vendor_response_code = data.vendor_response_code
        original.vendor_response_msg = data.vendor_response_msg
        original.distributor_response = TransactionSerializer(
            instance=original
        ).data
        original.save()
        raise ValidationError(original.distributor_response)


@shared_task(bind=True, name="run_full_transaction")
def run_full_transaction(self, transaction_uid, user_id):
    try:
        tm = timezone.now()
        original = Transaction.objects.get(uid=transaction_uid)
        service = original.st
        productId = original.pid
        skuID = original.sid
        amount = original.amt
        currency = original.crn
        operator = original.opr
        msisdn = original.msisdn
        request = original.distributor
        prod = request.distd.get(pid__pdn=productId, pid__Skuid=skuID)
        fx_amount = 0

        try:
            if service != prod.pid.pt:
                update_error(
                    error_code="-120054",
                    error_message="Product not found",
                    original_data=original,
                )
                return
            if service == 1:
                if service == 1 and amount > 0:
                    update_error(
                        error_code="-160018",
                        error_message="Service type selected is Plan, Please send amount 0",
                        original_data=original,
                    )
                    return
            if service == 2:
                if "BCD" in productId:
                    bcd = productId.split("_")
                    if len(bcd) >= 3:
                        bamount = int(bcd[1])

                        if currency != "MXN":
                            damount = convert_currency(currency, "MXN", amount)
                            converted_amount = damount["to"]["amt"]
                            if converted_amount < bamount:
                                update_error(
                                    error_code="-120085",
                                    error_message="Transaction amount is out of range",
                                    original_data=original,
                                )
                                return
                            diff_amount = converted_amount - bamount
                            fx_amount = convert_currency("MXN", currency, diff_amount)["to"]["amt"]
                            amount -= fx_amount
                try:
                    camount = convert_currency(
                        currency, prod.pid.crn.prefix, amount
                    )["to"]["amt"]
                except ValidationError:
                    update_error(
                        error_code="-20014",
                        error_message="Currency exchange rate not found",
                        original_data=original,
                    )
                    return

                if camount < prod.pid.min_range or camount > prod.pid.max_range:
                    update_error(
                        error_code="-120085",
                        error_message="Transaction amount is out of range",
                        original_data=original,
                    )
                    return
        except PC.DoesNotExist:
            update_error(
                error_code="-120016",
                error_message="Product not found in product group",
                original_data=original,
            )
            return

        vendor = prod.vid
        super_vendor = prod.svid

        if operator == TFEMXN or operator == TELEFONICA:
            vcrn = convert_currency(currency, vendor.crn.prefix, amount)
            amount = vcrn['to']["amt"]
            currency = vcrn['to']["crn"]

        # if operator == TISI:
        #     collection = consult_collection_tisi()
        #     consult_res = consult_debt_tisi(collection, original)
        #     original.amt = consult_res.get("monto_deuda")

        """
                ********************************** **************** **********************************
                                                   Check Limits
                ********************************** **************** **********************************
        """
        current_datetime = datetime.now()

        start_of_day = current_datetime.replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        end_of_day = current_datetime.replace(
            hour=23, minute=59, second=59, microsecond=999999
        )

        start_of_week = current_datetime - timedelta(days=current_datetime.weekday())
        start_of_week = start_of_week.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_week = start_of_week + timedelta(
            days=6, hours=23, minutes=59, seconds=59, microseconds=999999
        )

        start_of_month = current_datetime.replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
        end_of_month = (
                start_of_month.replace(month=start_of_month.month % 12 + 1)
                - timedelta(days=1)
        ).replace(hour=23, minute=59, second=59, microsecond=999999)

        ra_today = (
                Transaction.objects.filter(
                    opr=operator,
                    msisdn=msisdn,
                    created_at__range=(start_of_day, end_of_day),
                    status="S",
                    trans_id__contains="LT",
                ).aggregate(Sum("ra"))["ra__sum"]
                or 0
        )
        ra_weekly = (
                Transaction.objects.filter(
                    opr=operator,
                    msisdn=msisdn,
                    created_at__range=(start_of_week, end_of_week),
                    status="S",
                    trans_id__contains="LT",
                ).aggregate(Sum("ra"))["ra__sum"]
                or 0
        )
        ra_monthly = (
                Transaction.objects.filter(
                    opr=operator,
                    msisdn=msisdn,
                    created_at__range=(start_of_month, end_of_month),
                    status="S",
                    trans_id__contains="LT",
                ).aggregate(Sum("ra"))["ra__sum"]
                or 0
        )
        try:
            limit = CheckLimit.objects.get(msisdn=msisdn, distributor=request)
            distributor_limit = limit.distributor
            if distributor_limit.daily_limit and ra_today > distributor_limit.daily_limit:
                update_error(
                    error_code="-1201000",
                    error_message="You Have Exceeded Your Daily Limit",
                    original_data=original,
                )
                return

            if distributor_limit.weekly_limit and ra_weekly > distributor_limit.weekly_limit:
                update_error(
                    error_code="-1201001",
                    error_message="You Have Exceeded Your Weekly Limit",
                    original_data=original,
                )
                return

            if distributor_limit.monthly_limit and ra_monthly > distributor_limit.monthly_limit:
                update_error(
                    error_code="-1201002",
                    error_message="You Have Exceeded Your Monthly Limit",
                    original_data=original,
                )
                return
        except CheckLimit.DoesNotExist:
            CheckLimit.objects.create(msisdn=msisdn, distributor=request)

        check_if_msisdn(original.msisdn, original)
        data = deepcopy(original)
        with transaction.atomic():
            if currency == "MXN":
                target_currency = "MXN" if request.is_mxn_wallet else "USD"
            else:
                target_currency = currency

            us = WalletCurrency.objects.select_for_update().get(
                wallet_id__user_id=request, currency=target_currency
            )
            data.opening_balance = original.opening_balance = us.amount
            logger.info(f"Transaction {original.uid}: Opening Balance={us.amount}")
            data.pk = None
            original.vendor = data.vendor = vendor
            original.super_vendor = data.super_vendor = super_vendor
        # er = self.currency_conversion(
        #     currency, "MXN"
        # )
        is_flag = False
        product = MovieStarProducts.objects.filter(skuId=original.sid)
        if product.exists():
            product = product.first()
            is_flag = True
            target_currency = None

            if product.currency and product.currency.prefix == "PEN":
                target_currency = "PEN"
            elif product.currency and product.currency.prefix == "MXN":
                target_currency = "MXN"

            if target_currency:
                er = currency_conversion(currency, target_currency)
            if prod.pid.crn.prefix == "MXN":
                data.amt = prod.pid.price() if service == 1 else amount
                data.amt = data.amt / er
                prod.pid.crn.prefix = "USD"
            else:
                data.amt = prod.pid.price() if service == 1 else amount
        else:
            er = currency_conversion(
                currency, "MXN"
            )
            base_amt = prod.pid.price() if service == 1 else amount

            if currency == "MXN" and request.is_mxn_wallet:
                data.amt = round(base_amt * er, 3)
            else:
                data.amt = base_amt
        """
            ********************************** *********** **********************************
                                               calculation 
            ********************************** *********** **********************************
        """
        try:
            amt = convert_currency(prod.pid.crn.prefix.upper(), data.crn, data.amt)
        except ValidationError:
            update_error(
                error_code="-20014",
                error_message="Currency exchange rate not found",
                original_data=original,
            )
            return
        product_crn = amt["from"]
        user_crn = amt["to"]
        original.pcrn = data.pcrn = prod.pid.crn.prefix

        if currency == "MXN" and request.is_mxn_wallet:
            original.ca = data.ca = product_crn["amt"] / er
        else:
            original.ca = data.ca = product_crn["amt"]
            original.cr = data.cr = product_crn["cr"] if product_crn.get("cr") else 1

        """
            ********************************** Vendor **********************************
        """
        original.vc = data.vc = vendor.crn.prefix.upper()
        """
            ********************************** Distribution **********************************
        """

        if currency == "MXN" and request.is_mxn_wallet:
            original.ra = data.ra = (user_crn['amt'] + fx_amount) / er
            original.uc = data.uc = user_crn['crn']
        else:
            original.ra = data.ra = user_crn['amt'] + fx_amount
            original.uc = data.uc = user_crn['crn']

        """
            ********************************** *********** **********************************
                                               MovieStart 
            ********************************** *********** **********************************

        """
        is_flag = False
        product = MovieStarProducts.objects.filter(skuId=original.sid)
        if product.exists():
            product = product.first()
            is_flag = True
            price = convert_currency(original.crn, product.currency.prefix, original.ra)
            actual = price["to"]["amt"] - product.price
            original.ra -= convert_currency(product.currency.prefix, original.crn, actual)["to"]["amt"]
            # data.amt -= admin_cmn
            # ad.amount += admin_cmn
            # ad.save()
        """
            ********************************** Fx Margin **********************************
        """
        daam = data.ra - calculateAmount(data.ra, prod.fm)
        data.tx = original.tx = calculateAmount(daam, prod.tx)

        if currency == "MXN" and request.is_mxn_wallet:
            data.cm = original.cm = (calculateAmount(original.ra, prod.cmn)) * er
            data.daam = original.daam = daam
        else:
            data.cm = original.cm = calculateAmount(original.ra, prod.cmn)
            data.daam = original.daam = daam
        # if operator == TFEMXN or operator == TELEFONICA:
        #     data.amt = data.amt - data.tx
        """
            ********************************** Vendor Calculation **********************************
        """
        if service == 2 and prod.fr:
            er = currency_conversion(
                currency, "MXN"
            )
            rl = (original.ra * er)  # multiplying ra with actual exchange rate
            frc = (original.ra * prod.fr)  # multiplying ra with fixed rate
            arc = (original.ra - original.tx) * prod.fr  # deducting tax from ra and multiplying with fixed rate
            fm = rl - frc  # difference of rl and frc to calculate fx margin

            rc = arc / er  # converting ra to USD
            rfm = fm / er  # converting fm to USD
            data.fm = original.fm = rfm  # converted rfm stored in fm variable
            original.vaam = data.vaam = rc  # converted rc stored in vaam variable
            data.amt_mxn = original.amt_mxn = math.ceil(rc * er)
        else:
            er = currency_conversion(currency, "MXN")
            original.fm = data.fm = calculateAmount(original.ra, prod.fm)

            if "BCD" in productId:
                original.fm += fx_amount
                data.fm += fx_amount

            original.vaam = data.vaam = original.ra - original.fm - original.tx - prod.pid.bundle_fee
            data.amt_mxn = original.amt_mxn = math.ceil(data.vaam * er)

            is_flag = False
            product = MovieStarProducts.objects.filter(skuId=original.sid).first()

            if product:
                is_flag = True
                target_currency = None

                if product.currency and product.currency.prefix == "PEN":
                    target_currency = "PEN"
                elif product.currency and product.currency.prefix == "MXN":
                    target_currency = "MXN"

                if target_currency:
                    er = currency_conversion(currency, target_currency)

                    pr = product.price / er  # adjust if needed based on conversion direction
                    data.tx = original.tx = calculateAmount(pr, prod.tx)
                    original.vaam = data.vaam = pr - original.fm - original.tx
                    data.amt_mxn = original.amt_mxn = round(data.vaam * er)
                    original.vaam = data.vaam = data.amt_mxn / er

        # vaam = product_crn["amt"] - calculateAmount(product_crn["amt"], original.fm)
        data.fmc = original.fmc = (
            calculateAmount(product_crn["amt"], prod.fm)
            if user_crn.get("crn") != product_crn.get("crn")
            else 0
        )
        data.cmc = original.cmc = calculateAmount(original.vaam, prod.cmn)
        data.txc = original.txc = original.tx
        # data.vaam = original.vaam = vaam
        """
            ***************************** User Calculation *****************************
        """
        with transaction.atomic():

            if currency == "MXN":
                target_currency = "MXN" if request.is_mxn_wallet else "USD"
            else:
                target_currency = currency

            us = WalletCurrency.objects.select_for_update().get(
                wallet_id__user_id=request, currency=target_currency
            )
            logger.info(
                f"Transaction {original.uid}: Pre-update Balance={us.amount}, Deducting={user_crn['amt'] + fx_amount}")
            # Deduct amount directly, anb=True allows negative balance within limit
            us.amount -= user_crn["amt"] + fx_amount
            us.save()
            data.closing_balance = original.closing_balance = us.amount
            logger.info(f"Transaction {original.uid}: Closing Balance={us.amount}")
        vn = vendor.user_wallet.first().wallets.get(currency=vendor.crn.prefix.upper())
        try:
            vn.amount += convert_currency(
                product_crn["crn"], vendor.crn.prefix.upper(), product_crn["amt"]
            )["to"]["amt"]
        except ValidationError:
            update_error(
                error_code="-20014",
                error_message="Currency exchange rate not found",
                original_data=original,
            )
            return
        vn.save()
        data.amt = original.vaam if service == 2 else data.amt

        try:
            TfeMxnRequest(
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )
        except ValidationError:
            update_error(
                error_code="SVR1000",
                error_message="Generic Server Fault",
                original_data=original,
            )
            raise ValidationError(original.distributor_response)

        serialized = TransactionSerializer(instance=original, context={"hide_uid": True}).data

        original.distributor_response = serialized
        data.ended_at = original.ended_at = timezone.now()
        response_time = data.ended_at - data.created_at
        topbun_time = data.ended_at - tm
        data.response_time = original.response_time = response_time.total_seconds()
        data.tp_bn_time = original.tp_bn_time = topbun_time.total_seconds()
        original.save()
        data.save()

        logger.info(f"Celery Task Complete: Transaction {transaction_uid} processed successfully")

    except Exception as e:
        logger.exception(f"Celery Task Failed: Error processing transaction {transaction_uid}")
        raise e
