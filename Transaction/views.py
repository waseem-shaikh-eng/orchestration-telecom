import json
import math
import random
from copy import deepcopy
from datetime import datetime, timedelta
from django.db.models import Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated as AuthorizeDistributor
from rest_framework.response import Response
from MasterData.models import CheckLimit, MovieStarProducts
from Utils.models import BlockNumber
from .Services import telephonicaRequest, altanRequest, elsvRequest, TfeMxnRequest, TfeTisiRequest, LatamRequest, \
    TelefonicaIsoRequest, TfeMxn2Request
from .models import Transaction, UnknownSubscriber, TransactionMxn
from rest_framework.viewsets import ModelViewSet
from .Serializer import GetTransactionStatusSerializer, TransactionSerializer, TransactionCustomSerializer, \
    GetTransactionMxnStatusSerializer
from Products.models import PC
from Balance.models import ExchangeRate, WalletCurrency, Wallet
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.views import APIView
from Authentication.models import User
from rest_framework.status import HTTP_200_OK
from DistributorAPI.helper import date_difference, find_key_in_nested_object
from .helper import convert_currency, calculateAmount, get_msisdn_Info, update_error, get_msisdn_Info_for_latsv, \
    sendRequestQuerySubs, update_error2
from DistributorAPI.helper import exchange_rate_date
from django.db import transaction
from DistributorAPI.Constant import MVNO, TELEFONICA, TFESV, TFEMXN, MXNPAN, LATAM, CLARO, ENTEL, BITEL, TELEFONICA_ISO, \
    MOVISTAR, M283, M271, M185, M246, M173, M156, M186
from Transaction.tasks import run_full_transaction
import logging

# Setup logging
logger = logging.getLogger(__name__)


def getAdminUser():
    return User.objects.filter(is_superuser=True).first()


class TransactionDistributorView(ModelViewSet):
    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer
    permission_classes = [AuthorizeDistributor]
    lookup_field = "uid"

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """
        ********************************** **************** **********************************
                                           Collect Variable
        ********************************** **************** **********************************
        """
        amount = request.data.get("Amount")

        # Strict type check: only allow int or float, not str (even if numeric)
        if not isinstance(amount, (int, float)):
            return Response(
                {"message": "Please send amount in float or integer, not string."},
                status=status.HTTP_400_BAD_REQUEST
            )
        request.data["Amount"] = amount
        request.data["distributor"] = request.user.pk
        instance = super().create(request, *args, **kwargs)
        original = self.queryset.select_for_update().get(uid=instance.data["uid"])
        service = request.data["service"]
        operator = request.data["operator"]
        currency = request.data["currency"]
        msisdn = request.data["targetMSISDN"]
        productId = request.data["productId"]
        original.distributor_request = request.data
        fx_amount = 0

        """
            ********************************** **************** **********************************
                                               Blocked Number 
            ********************************** **************** **********************************
        """

        # today_date = datetime.now().date()
        # previous_date = today_date - timedelta(days=1)
        # bn = BlockNumber.objects.filter(msisdn=msisdn)
        #
        # if bn:
        #     if any(bn_obj.created_at.date() == today_date for bn_obj in bn):
        #         pass
        #     else:
        #         bn.filter(created_at__lt=today_date).delete()
        #
        #     update_error(
        #         error_code="-1201002",
        #         error_message="Your Daily Transaction Try Exceeded",
        #         original_data=original,
        #     )
        #     return Response(original.distributor_response)
        """
            ********************************** **************** **********************************
                                               Verify Wallet and Balance 
            ********************************** **************** **********************************
        """
        try:
            if operator in [TFEMXN, TELEFONICA]:
                # request ke currency field ke basis pe condition lagayi gayi hai
                if request.data.get("currency") == "MXN":
                    request.data["currency"] = 'MXN' if request.user.is_mxn_wallet else 'USD'
                else:
                    request.data["currency"] = 'USD'

            user_wallet = self.validate(request.data, request.user)  # Locks the wallet
            logger.info(f"Transaction {original.uid}: Validated wallet, amount={user_wallet.amount}")

        except ValidationError:
            update_error(
                error_code="-120008",
                error_message="balance not sufficient for Pouch(Wallet)",
                original_data=original,
            )
            return Response(original.distributor_response)

        except PermissionDenied:
            update_error(
                error_code="-160019",
                error_message="Invalid currency",
                original_data=original,
            )
            return Response(original.distributor_response)
        """
            ********************************** **************** **********************************
                                               Verify Operator and Product 
            ********************************** **************** **********************************
        """

        try:
            if operator == MXNPAN:
                prod = self.verify_product_telephonica(request, original)
                # prod = self.verify_product_tfemxn(request, original)
            elif operator == MVNO:
                beId, product = get_msisdn_Info(original, original.msisdn)

                # Dynamically update the operator based on beId
                if beId in ["283", "271", "185", "246", "173", "156", "186"]:
                    original.opr = beId  # Update the operator
                    operator = beId  # Update the current operator variable as well

                # Call verify_product_altan with the updated operator
                prod = self.verify_product_altan(request, original, product)
            elif operator == TFESV:
                prod = self.verify_product_tfesv(request, original)
            # elif operator == TFEMXN:
            #     prod = self.verify_product_tfemxn(request, original)
            elif operator == TELEFONICA:
                prod = self.verify_product_tfemxn(request, original)
            elif operator == CLARO or ENTEL or BITEL or MOVISTAR:
                prod = self.verify_product_tisi(request, original)
            elif operator == LATAM:
                prod = self.verify_product_latam(request, original)
            elif operator == TELEFONICA_ISO:
                prod = self.verify_product_tel_iso(request, original)
            else:
                update_error(
                    error_code="-120041",
                    error_message="Provider not found for Vendor",
                    original_data=original,
                )
                return Response(original.distributor_response)
        except ValidationError:
            update_error(
                error_code="-120054",
                error_message="Product not found",
                original_data=original,
            )
            return Response(original.distributor_response)

        # try:
        #     if operator == TFEMXN or operator == TELEFONICA:
        #         query_subs = sendRequestQuerySubs(original)
        # except ValidationError as e:
        #     update_error(error_code=find_key_in_nested_object(e.args[0], 'code'),
        #                  error_message=find_key_in_nested_object(e.args[0], 'message'),
        #                  original_data=original)
        #     return Response(original.distributor_response)

        def generate_unique_ven_transid():
            while True:
                ven_transid = str(random.randint(10 ** 11, 10 ** 12 - 1))
                if not Transaction.objects.filter(ven_transid=ven_transid).exists():
                    return ven_transid

        if operator in ["TELEFONICA", "TFEMXN"]:
            try:
                sendRequestQuerySubs(original)
                temp_trans_id = str(original.trans_id)[:10]
                original.trans_id = temp_trans_id
                ven_transid = generate_unique_ven_transid()
                original.ven_transid = ven_transid
                original.status = "F"
                original.ended_at = timezone.now()
                response_time = original.ended_at - original.created_at
                random_time = round(random.uniform(2, 4), 4)
                original.dist_response_time = random_time
                original.actual_response_time = response_time.total_seconds()
                original.save()

                run_full_transaction.delay(str(original.uid), request.user.id)

                return Response({
                    "Amount": amount,
                    "productId": productId,
                    "currency": currency,
                    "service": service,
                    "trans_id": temp_trans_id,
                    "status": "SUCCESS",
                    "created_at": original.created_at,
                    "ven_transid": ven_transid,
                    # "response_code": "1",
                    # "response_message": None,
                    "response_code": "10",
                    "response_message": "Transaction is accepted and is being processed",
                    "vendor_response_msg": "Success",
                    "vendor_response_code": "0",
                    "dist_transid": original.dist_transid,
                    "ended_at": original.ended_at
                }, status=status.HTTP_200_OK)

            except ValidationError as e:
                original.ended_at = timezone.now()
                response_time = original.ended_at - original.created_at
                random_time = round(random.uniform(0.5, 1.5), 4)
                original.dist_response_time = random_time
                original.actual_response_time = response_time.total_seconds()
                original.save()
                update_error(
                    error_code=find_key_in_nested_object(e.args[0], 'code'),
                    error_message=find_key_in_nested_object(e.args[0], 'message'),
                    original_data=original
                )
                return Response(original.distributor_response)
        """
            ********************************** **************** **********************************
                                               Verify Wallet and Balance 
            ********************************** **************** **********************************
        """
        try:
            if service != prod.pid.pt:
                update_error(
                    error_code="-120054",
                    error_message="Product not found",
                    original_data=original,
                )
                return Response(original.distributor_response)
            if service == 1:
                if service == 1 and amount > 0:
                    update_error(
                        error_code="-160018",
                        error_message="Service type selected is Plan, Please send amount 0",
                        original_data=original,
                    )
                    return Response(original.distributor_response)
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
                                return Response(original.distributor_response)
                            diff_amount = converted_amount - bamount
                            fx_amount = convert_currency("MXN", currency, diff_amount)["to"]["amt"]
                            amount -= fx_amount
                try:
                    camount = self.exchange_currency(
                        currency, prod.pid.crn.prefix, amount
                    )
                except ValidationError:
                    update_error(
                        error_code="-20014",
                        error_message="Currency exchange rate not found",
                        original_data=original,
                    )
                    return Response(original.distributor_response)

                if camount < prod.pid.min_range or camount > prod.pid.max_range:
                    update_error(
                        error_code="-120085",
                        error_message="Transaction amount is out of range",
                        original_data=original,
                    )
                    return Response(original.distributor_response)
        except PC.DoesNotExist:
            update_error(
                error_code="-120016",
                error_message="Product not found in product group",
                original_data=original,
            )
            return Response(original.distributor_response)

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
            limit = CheckLimit.objects.get(msisdn=msisdn, distributor=request.user)
            distributor_limit = limit.distributor
            if distributor_limit.daily_limit and ra_today > distributor_limit.daily_limit:
                update_error(
                    error_code="-1201000",
                    error_message="You Have Exceeded Your Daily Limit",
                    original_data=original,
                )
                return Response(original.distributor_response)

            if distributor_limit.weekly_limit and ra_weekly > distributor_limit.weekly_limit:
                update_error(
                    error_code="-1201001",
                    error_message="You Have Exceeded Your Weekly Limit",
                    original_data=original,
                )
                return Response(original.distributor_response)

            if distributor_limit.monthly_limit and ra_monthly > distributor_limit.monthly_limit:
                update_error(
                    error_code="-1201002",
                    error_message="You Have Exceeded Your Monthly Limit",
                    original_data=original,
                )
                return Response(original.distributor_response)
        except CheckLimit.DoesNotExist:
            CheckLimit.objects.create(msisdn=msisdn, distributor=request.user)

        self.check_if_msisdn(original.msisdn, original)
        data = deepcopy(original)
        with transaction.atomic():
            req_currency = request.data.get("currency", "USD")  # Default to USD if not provided

            if req_currency == "MXN":
                target_currency = "MXN" if request.user.is_mxn_wallet else "USD"
            else:
                target_currency = req_currency

            us = WalletCurrency.objects.select_for_update().get(
                wallet_id__user_id=request.user, currency=target_currency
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
                er = self.currency_conversion(currency, target_currency)
            if prod.pid.crn.prefix == "MXN":
                data.amt = prod.pid.price() if service == 1 else amount
                data.amt = data.amt / er
                prod.pid.crn.prefix = "USD"
            else:
                data.amt = prod.pid.price() if service == 1 else amount
        else:
            er = self.currency_conversion(
                currency, "MXN"
            )
            base_amt = prod.pid.price() if service == 1 else amount
            req_currency = request.data.get("currency", "USD")

            if req_currency == "MXN" and request.user.is_mxn_wallet:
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
            return Response(original.distributor_response)
        product_crn = amt["from"]
        user_crn = amt["to"]
        original.pcrn = data.pcrn = prod.pid.crn.prefix
        req_currency = request.data.get("currency", "USD")

        if req_currency == "MXN" and request.user.is_mxn_wallet:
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
        req_currency = request.data.get("currency", "USD")

        if req_currency == "MXN" and request.user.is_mxn_wallet:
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
        req_currency = request.data.get("currency", "USD")

        if req_currency == "MXN" and request.user.is_mxn_wallet:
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
            er = self.currency_conversion(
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
            er = self.currency_conversion(currency, "MXN")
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
                    er = self.currency_conversion(currency, target_currency)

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
            req_currency = request.data.get("currency", "USD")  # Default to USD if not provided

            if req_currency == "MXN":
                target_currency = "MXN" if request.user.is_mxn_wallet else "USD"
            else:
                target_currency = req_currency

            us = WalletCurrency.objects.select_for_update().get(
                wallet_id__user_id=request.user, currency=target_currency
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
            return Response(original.distributor_response)
        vn.save()
        data.amt = original.vaam if service == 2 else data.amt

        ALTAN_OPRS = {M283, M271, M185, M246, M173, M156, M186}
        TISI_OPRS = {CLARO, ENTEL, BITEL, MOVISTAR}

        if original.opr == MXNPAN:
            telephonicaRequest(
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )

        elif original.opr in ALTAN_OPRS:
            altanRequest(
                request=request,
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )

        elif original.opr == TFESV:
            get_msisdn_Info_for_latsv(original)
            elsvRequest(
                request=request,
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )

        elif original.opr == TELEFONICA:
            try:
                TfeMxnRequest(
                    request=request,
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

        elif original.opr in TISI_OPRS:
            TfeTisiRequest(
                request=request,
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )

        elif original.opr == LATAM:
            LatamRequest(
                request=request,
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )

        elif original.opr == TELEFONICA_ISO:
            TelefonicaIsoRequest(
                request=request,
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )

        serialized = TransactionSerializer(instance=original, context={"hide_uid": True}).data

        original.distributor_response = serialized
        data.ended_at = original.ended_at = timezone.now()
        response_time = data.ended_at - data.created_at
        data.response_time = original.response_time = response_time.total_seconds()
        original.save()
        data.save()
        return Response(original.distributor_response, status=HTTP_200_OK)

    def verify_product_telephonica(self, request, original):
        try:
            data = request.user.distd.exclude(pid__alias_name="")
            return data.get(
                pid__pdn=request.data["productId"], pid__Skuid=request.data["skuID"]
            )
        except PC.DoesNotExist:
            update_error(
                error_code="-120054",
                error_message="Product not found",
                original_data=original,
            )
            raise ValidationError(original.distributor_response)

    def verify_product_altan(self, request, original, product):
        try:
            return request.user.distd.get(
                pid__pdn=request.data["productId"],
                pid__Skuid=request.data["skuID"],
                pid__product__iexact=product,
            )

        except PC.DoesNotExist:
            update_error(
                error_code="-120054",
                error_message="Product not found",
                original_data=original,
            )
            raise ValidationError(original.distributor_response)

    def verify_product_tfesv(self, request, original):
        try:
            return request.user.distd.get(
                pid__pdn=request.data["productId"], pid__Skuid=request.data["skuID"]
            )

        except PC.DoesNotExist:
            update_error(
                error_code="-120054",
                error_message="Product not found",
                original_data=original,
            )
            raise ValidationError(original.distributor_response)

    def verify_product_tfemxn(self, request, original):
        try:
            return request.user.distd.get(pid__pdn=request.data['productId'], pid__Skuid=request.data['skuID'])

        except PC.DoesNotExist:
            update_error(error_code='-120054',
                         error_message="Product not found",
                         original_data=original)
            raise ValidationError(original.distributor_response)

    def verify_product_tisi(self, request, original):
        try:
            return request.user.distd.get(pid__pdn=request.data['productId'], pid__Skuid=request.data['skuID'])

        except PC.DoesNotExist:
            update_error(error_code='-120054',
                         error_message="Product not found",
                         original_data=original)
            raise ValidationError(original.distributor_response)

    def verify_product_latam(self, request, original):
        try:
            return request.user.distd.get(pid__pdn=request.data['productId'], pid__Skuid=request.data['skuID'])

        except PC.DoesNotExist:
            update_error(error_code='-120054',
                         error_message="Product not found",
                         original_data=original)
            raise ValidationError(original.distributor_response)

    def verify_product_tel_iso(self, request, original):
        try:
            return request.user.distd.get(pid__pdn=request.data['productId'], pid__Skuid=request.data['skuID'])

        except PC.DoesNotExist:
            update_error(error_code='-120054',
                         error_message="Product not found",
                         original_data=original)
            raise ValidationError(original.distributor_response)

    def check_if_msisdn(self, msisdn, original):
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

    def save_if_msisdn_error(self, msisdn, message, code):
        data = UnknownSubscriber.objects.create(
            msisdn=msisdn, vendor_response_msg=message, vendor_response_code=code
        )
        return data

    def calculateAdminCommission(self, vendor, amount, product_type):
        total = 0
        if product_type == 2:
            total = calculateAmount(amount, vendor.tca) + calculateAmount(
                amount, vendor.soct
            )
        elif product_type == 1:
            total = calculateAmount(amount, vendor.pca) + calculateAmount(
                amount, vendor.soca
            )
        return total

    def currency_conversion(self, from_crn, to_crn):
        td = exchange_rate_date()

        if from_crn == to_crn:
            return 1
        try:
            ex = ExchangeRate.objects.filter(
                fcn=from_crn, tcn=to_crn, **td
            ).last()
            return ex.tcr
        except ExchangeRate.DoesNotExist:
            raise ValidationError("Exchange Rate not found for currency")

    def exchange_currency(self, from_c, to_c, amount):
        td = exchange_rate_date()
        if from_c == to_c:
            return amount
        try:
            ex = ExchangeRate.objects.get(fcn=from_c, tcn=to_c, **td)
            total = ex.tcr * float(amount)
            return total
        except ExchangeRate.DoesNotExist:
            raise ValidationError("Exchange Rate not found for currency")

    def validate(self, data, user):
        with transaction.atomic():
            try:
                # Correctly access WalletCurrency through user_wallet and wallets
                us = user.user_wallet.first().wallets.select_for_update().get(currency=data["currency"])
            except (Wallet.DoesNotExist, WalletCurrency.DoesNotExist):
                raise PermissionDenied("Invalid Currency or Wallet not found")
            # Check balance for anb=False or negative balance limit
            transaction_amount = float(data["Amount"])
            if not user.anb and us.amount < transaction_amount:
                raise ValidationError("balance not sufficient for Pouch(Wallet)")
            if user.anb and user.negative_balance_limit is not None:
                # Calculate post-transaction balance
                post_transaction_balance = us.amount - transaction_amount
                # Treat negative_balance_limit as absolute value
                max_negative_balance = abs(user.negative_balance_limit)
                # Check if negative balance exceeds the limit
                if post_transaction_balance < -max_negative_balance:
                    raise ValidationError(
                        f"Transaction would exceed negative balance limit of {max_negative_balance}"
                    )
            return us


class TransactionWebhook(ModelViewSet):
    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer
    permission_classes = [AuthorizeDistributor]
    lookup_field = "uid"

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """
        ********************************** **************** **********************************
                                           Collect Variable
        ********************************** **************** **********************************
        """
        amount = request.data.get("Amount")

        # Strict type check: only allow int or float, not str (even if numeric)
        if not isinstance(amount, (int, float)):
            return Response(
                {"message": "Please send amount in float or integer, not string."},
                status=status.HTTP_400_BAD_REQUEST
            )
        request.data["Amount"] = amount
        request.data["distributor"] = request.user.pk
        instance = super().create(request, *args, **kwargs)
        original = self.queryset.get(uid=instance.data["uid"])
        service = request.data["service"]
        operator = request.data["operator"]
        currency = request.data["currency"]
        msisdn = request.data["targetMSISDN"]
        productId = request.data["productId"]
        original.distributor_request = request.data
        fx_amount = 0

        """
            ********************************** **************** **********************************
                                               Blocked Number 
            ********************************** **************** **********************************
        """

        # today_date = datetime.now().date()
        # previous_date = today_date - timedelta(days=1)
        # bn = BlockNumber.objects.filter(msisdn=msisdn)
        #
        # if bn:
        #     if any(bn_obj.created_at.date() == today_date for bn_obj in bn):
        #         pass
        #     else:
        #         bn.filter(created_at__lt=today_date).delete()
        #
        #     update_error(
        #         error_code="-1201002",
        #         error_message="Your Daily Transaction Try Exceeded",
        #         original_data=original,
        #     )
        #     return Response(original.distributor_response)
        """
            ********************************** **************** **********************************
                                               Verify Wallet and Balance 
            ********************************** **************** **********************************
        """
        try:
            if operator in [TFEMXN, TELEFONICA]:
                # request ke currency field ke basis pe condition lagayi gayi hai
                if request.data.get("currency") == "MXN":
                    request.data["currency"] = 'MXN' if request.user.is_mxn_wallet else 'USD'
                else:
                    request.data["currency"] = 'USD'

            user_wallet = self.validate(request.data, request.user)  # Locks the wallet
            logger.info(f"Transaction {original.uid}: Validated wallet, amount={user_wallet.amount}")

        except ValidationError:
            update_error(
                error_code="-120008",
                error_message="balance not sufficient for Pouch(Wallet)",
                original_data=original,
            )
            return Response(original.distributor_response)

        except PermissionDenied:
            update_error(
                error_code="-160019",
                error_message="Invalid currency",
                original_data=original,
            )
            return Response(original.distributor_response)
        """
            ********************************** **************** **********************************
                                               Verify Operator and Product 
            ********************************** **************** **********************************
        """

        try:
            if operator == MXNPAN:
                prod = self.verify_product_telephonica(request, original)
                # prod = self.verify_product_tfemxn(request, original)
            elif operator == MVNO:
                beId, product = get_msisdn_Info(original, original.msisdn)

                # Dynamically update the operator based on beId
                if beId in ["283", "271", "185"]:
                    original.opr = beId  # Update the operator
                    operator = beId  # Update the current operator variable as well

                # Call verify_product_altan with the updated operator
                prod = self.verify_product_altan(request, original, product)
            elif operator == TFESV:
                prod = self.verify_product_tfesv(request, original)
            # elif operator == TFEMXN:
            #     prod = self.verify_product_tfemxn(request, original)
            elif operator == TELEFONICA:
                prod = self.verify_product_tfemxn(request, original)
            elif operator == CLARO or ENTEL or BITEL or MOVISTAR:
                prod = self.verify_product_tisi(request, original)
            elif operator == LATAM:
                prod = self.verify_product_latam(request, original)
            elif operator == TELEFONICA_ISO:
                prod = self.verify_product_tel_iso(request, original)
            else:
                update_error(
                    error_code="-120041",
                    error_message="Provider not found for Vendor",
                    original_data=original,
                )
                return Response(original.distributor_response)
        except ValidationError:
            update_error(
                error_code="-120054",
                error_message="Product not found",
                original_data=original,
            )
            return Response(original.distributor_response)
        try:
            if operator == TFEMXN or operator == TELEFONICA:
                query_subs = sendRequestQuerySubs(original)
        except ValidationError as e:
            update_error(error_code=find_key_in_nested_object(e.args[0], 'code'),
                         error_message=find_key_in_nested_object(e.args[0], 'message'),
                         original_data=original)
            return Response(original.distributor_response)
        """
            ********************************** **************** **********************************
                                               Verify Wallet and Balance 
            ********************************** **************** **********************************
        """
        try:
            if service != prod.pid.pt:
                update_error(
                    error_code="-120054",
                    error_message="Product not found",
                    original_data=original,
                )
                return Response(original.distributor_response)
            if service == 1:
                if service == 1 and amount > 0:
                    update_error(
                        error_code="-160018",
                        error_message="Service type selected is Plan, Please send amount 0",
                        original_data=original,
                    )
                    return Response(original.distributor_response)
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
                                return Response(original.distributor_response)
                            diff_amount = converted_amount - bamount
                            fx_amount = convert_currency("MXN", currency, diff_amount)["to"]["amt"]
                            amount -= fx_amount
                try:
                    camount = self.exchange_currency(
                        currency, prod.pid.crn.prefix, amount
                    )
                except ValidationError:
                    update_error(
                        error_code="-20014",
                        error_message="Currency exchange rate not found",
                        original_data=original,
                    )
                    return Response(original.distributor_response)

                if camount < prod.pid.min_range or camount > prod.pid.max_range:
                    update_error(
                        error_code="-120085",
                        error_message="Transaction amount is out of range",
                        original_data=original,
                    )
                    return Response(original.distributor_response)
        except PC.DoesNotExist:
            update_error(
                error_code="-120016",
                error_message="Product not found in product group",
                original_data=original,
            )
            return Response(original.distributor_response)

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
            limit = CheckLimit.objects.get(msisdn=msisdn, distributor=request.user)
            distributor_limit = limit.distributor
            if distributor_limit.daily_limit and ra_today > distributor_limit.daily_limit:
                update_error(
                    error_code="-1201000",
                    error_message="You Have Exceeded Your Daily Limit",
                    original_data=original,
                )
                return Response(original.distributor_response)

            if distributor_limit.weekly_limit and ra_weekly > distributor_limit.weekly_limit:
                update_error(
                    error_code="-1201001",
                    error_message="You Have Exceeded Your Weekly Limit",
                    original_data=original,
                )
                return Response(original.distributor_response)

            if distributor_limit.monthly_limit and ra_monthly > distributor_limit.monthly_limit:
                update_error(
                    error_code="-1201002",
                    error_message="You Have Exceeded Your Monthly Limit",
                    original_data=original,
                )
                return Response(original.distributor_response)
        except CheckLimit.DoesNotExist:
            CheckLimit.objects.create(msisdn=msisdn, distributor=request.user)

        self.check_if_msisdn(original.msisdn, original)
        data = deepcopy(original)
        with transaction.atomic():
            req_currency = request.data.get("currency", "USD")  # Default to USD if not provided

            if req_currency == "MXN":
                target_currency = "MXN" if request.user.is_mxn_wallet else "USD"
            else:
                target_currency = req_currency

            us = WalletCurrency.objects.select_for_update().get(
                wallet_id__user_id=request.user, currency=target_currency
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
                er = self.currency_conversion(currency, target_currency)
            if prod.pid.crn.prefix == "MXN":
                data.amt = prod.pid.price() if service == 1 else amount
                data.amt = data.amt / er
                prod.pid.crn.prefix = "USD"
            else:
                data.amt = prod.pid.price() if service == 1 else amount
        else:
            er = self.currency_conversion(
                currency, "MXN"
            )
            base_amt = prod.pid.price() if service == 1 else amount
            req_currency = request.data.get("currency", "USD")

            if req_currency == "MXN" and request.user.is_mxn_wallet:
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
            return Response(original.distributor_response)
        product_crn = amt["from"]
        user_crn = amt["to"]
        original.pcrn = data.pcrn = prod.pid.crn.prefix
        req_currency = request.data.get("currency", "USD")

        if req_currency == "MXN" and request.user.is_mxn_wallet:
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
        req_currency = request.data.get("currency", "USD")

        if req_currency == "MXN" and request.user.is_mxn_wallet:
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
        req_currency = request.data.get("currency", "USD")

        if req_currency == "MXN" and request.user.is_mxn_wallet:
            data.cm = original.cm = (calculateAmount(daam, prod.cmn)) * er
            data.daam = original.daam = daam
        else:
            data.cm = original.cm = calculateAmount(daam, prod.cmn)
            data.daam = original.daam = daam
        # if operator == TFEMXN or operator == TELEFONICA:
        #     data.amt = data.amt - data.tx
        """
            ********************************** Vendor Calculation **********************************
        """
        if service == 2 and prod.fr:
            er = self.currency_conversion(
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
            er = self.currency_conversion(currency, "MXN")
            original.fm = data.fm = calculateAmount(original.ra, prod.fm)

            if "BCD" in productId:
                original.fm += fx_amount
                data.fm += fx_amount

            original.vaam = data.vaam = original.ra - original.fm - original.tx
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
                    er = self.currency_conversion(currency, target_currency)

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
            req_currency = request.data.get("currency", "USD")  # Default to USD if not provided

            if req_currency == "MXN":
                target_currency = "MXN" if request.user.is_mxn_wallet else "USD"
            else:
                target_currency = req_currency

            us = WalletCurrency.objects.select_for_update().get(
                wallet_id__user_id=request.user, currency=target_currency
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
            return Response(original.distributor_response)
        vn.save()
        data.amt = original.vaam if service == 2 else data.amt

        ALTAN_OPRS = {M283, M271, M185, M246, M173, M156, M186}
        TISI_OPRS = {CLARO, ENTEL, BITEL, MOVISTAR}

        if original.opr == MXNPAN:
            telephonicaRequest(
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )

        elif original.opr in ALTAN_OPRS:
            altanRequest(
                request=request,
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )

        elif original.opr == TFESV:
            get_msisdn_Info_for_latsv(original)
            elsvRequest(
                request=request,
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )

        elif original.opr == TELEFONICA:
            try:
                TfeMxnRequest(
                    request=request,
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

        elif original.opr in TISI_OPRS:
            TfeTisiRequest(
                request=request,
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )

        elif original.opr == LATAM:
            LatamRequest(
                request=request,
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )

        elif original.opr == TELEFONICA_ISO:
            TelefonicaIsoRequest(
                request=request,
                data=data,
                original=original,
                distributor=us,
                vendor=vendor,
                vendor_wallet=vn,
            )

        original.distributor_response = TransactionSerializer(instance=original).data
        data.ended_at = original.ended_at = timezone.now()
        response_time = data.ended_at - data.created_at
        data.response_time = original.response_time = response_time.total_seconds()
        original.save()
        data.save()
        return Response(original.distributor_response, status=HTTP_200_OK)

    def verify_product_telephonica(self, request, original):
        try:
            data = request.user.distd.exclude(pid__alias_name="")
            return data.get(
                pid__pdn=request.data["productId"], pid__Skuid=request.data["skuID"]
            )
        except PC.DoesNotExist:
            update_error(
                error_code="-120054",
                error_message="Product not found",
                original_data=original,
            )
            raise ValidationError(original.distributor_response)

    def verify_product_altan(self, request, original, product):
        try:
            return request.user.distd.get(
                pid__pdn=request.data["productId"],
                pid__Skuid=request.data["skuID"],
                pid__product__iexact=product,
            )

        except PC.DoesNotExist:
            update_error(
                error_code="-120054",
                error_message="Product not found",
                original_data=original,
            )
            raise ValidationError(original.distributor_response)

    def verify_product_tfesv(self, request, original):
        try:
            return request.user.distd.get(
                pid__pdn=request.data["productId"], pid__Skuid=request.data["skuID"]
            )

        except PC.DoesNotExist:
            update_error(
                error_code="-120054",
                error_message="Product not found",
                original_data=original,
            )
            raise ValidationError(original.distributor_response)

    def verify_product_tfemxn(self, request, original):
        try:
            return request.user.distd.get(pid__pdn=request.data['productId'], pid__Skuid=request.data['skuID'])

        except PC.DoesNotExist:
            update_error(error_code='-120054',
                         error_message="Product not found",
                         original_data=original)
            raise ValidationError(original.distributor_response)

    def verify_product_tisi(self, request, original):
        try:
            return request.user.distd.get(pid__pdn=request.data['productId'], pid__Skuid=request.data['skuID'])

        except PC.DoesNotExist:
            update_error(error_code='-120054',
                         error_message="Product not found",
                         original_data=original)
            raise ValidationError(original.distributor_response)

    def verify_product_latam(self, request, original):
        try:
            return request.user.distd.get(pid__pdn=request.data['productId'], pid__Skuid=request.data['skuID'])

        except PC.DoesNotExist:
            update_error(error_code='-120054',
                         error_message="Product not found",
                         original_data=original)
            raise ValidationError(original.distributor_response)

    def verify_product_tel_iso(self, request, original):
        try:
            return request.user.distd.get(pid__pdn=request.data['productId'], pid__Skuid=request.data['skuID'])

        except PC.DoesNotExist:
            update_error(error_code='-120054',
                         error_message="Product not found",
                         original_data=original)
            raise ValidationError(original.distributor_response)

    def check_if_msisdn(self, msisdn, original):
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

    def save_if_msisdn_error(self, msisdn, message, code):
        data = UnknownSubscriber.objects.create(
            msisdn=msisdn, vendor_response_msg=message, vendor_response_code=code
        )
        return data

    def calculateAdminCommission(self, vendor, amount, product_type):
        total = 0
        if product_type == 2:
            total = calculateAmount(amount, vendor.tca) + calculateAmount(
                amount, vendor.soct
            )
        elif product_type == 1:
            total = calculateAmount(amount, vendor.pca) + calculateAmount(
                amount, vendor.soca
            )
        return total

    def currency_conversion(self, from_crn, to_crn):
        td = exchange_rate_date()

        if from_crn == to_crn:
            return 1
        try:
            ex = ExchangeRate.objects.filter(
                fcn=from_crn, tcn=to_crn, **td
            ).last()
            return ex.tcr
        except ExchangeRate.DoesNotExist:
            raise ValidationError("Exchange Rate not found for currency")

    def exchange_currency(self, from_c, to_c, amount):
        td = exchange_rate_date()
        if from_c == to_c:
            return amount
        try:
            ex = ExchangeRate.objects.get(fcn=from_c, tcn=to_c, **td)
            total = ex.tcr * float(amount)
            return total
        except ExchangeRate.DoesNotExist:
            raise ValidationError("Exchange Rate not found for currency")

    def validate(self, data, user):
        with transaction.atomic():
            try:
                # Correctly access WalletCurrency through user_wallet and wallets
                us = user.user_wallet.first().wallets.select_for_update().get(currency=data["currency"])
            except (Wallet.DoesNotExist, WalletCurrency.DoesNotExist):
                raise PermissionDenied("Invalid Currency or Wallet not found")
            # Check balance for anb=False or negative balance limit
            transaction_amount = float(data["Amount"])
            if not user.anb and us.amount < transaction_amount:
                raise ValidationError("balance not sufficient for Pouch(Wallet)")
            if user.anb and user.negative_balance_limit is not None:
                # Calculate post-transaction balance
                post_transaction_balance = us.amount - transaction_amount
                # Treat negative_balance_limit as absolute value
                max_negative_balance = abs(user.negative_balance_limit)
                # Check if negative balance exceeds the limit
                if post_transaction_balance < -max_negative_balance:
                    raise ValidationError(
                        f"Transaction would exceed negative balance limit of {max_negative_balance}"
                    )
            return us


class GetTransactionStatusAPIView(APIView):
    queryset = Transaction.objects.all()
    serializer_class = GetTransactionStatusSerializer
    permission_classes = [AuthorizeDistributor]

    def post(self, request):
        date = request.data.get("date")
        if date:
            data = date_difference(date)
            del request.data["date"]
            request.data.update(data)
        transaction = (Transaction.objects.filter(**request.data).
                       exclude(distributor_response__isnull=True).exclude(distributor_response=""))
        data = GetTransactionStatusSerializer(instance=transaction, many=True)
        return Response(data.data, status=HTTP_200_OK)


class GetTransactionMxnStatusAPIView(APIView):
    queryset = TransactionMxn.objects.all()
    serializer_class = GetTransactionMxnStatusSerializer
    permission_classes = [AuthorizeDistributor]

    def post(self, request):
        date = request.data.get('date')
        if date:
            data = date_difference(date)
            del request.data['date']
            request.data.update(data)
        transaction = TransactionMxn.objects.filter(**request.data)
        data = GetTransactionMxnStatusSerializer(instance=transaction, many=True)
        return Response(data.data, status=HTTP_200_OK)


class QuerySubsAPIView(ModelViewSet):
    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer
    permission_classes = [AuthorizeDistributor]
    lookup_field = "uid"

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """
        ********************************** **************** **********************************
                                           Collect Variable
        ********************************** **************** **********************************
        """
        amount = request.data.get("Amount")

        if not isinstance(amount, (int, float)):
            return Response(
                {"message": "Please send amount in float or integer, not string."},
                status=status.HTTP_400_BAD_REQUEST
            )

        request.data["Amount"] = amount
        request.data["distributor"] = request.user.pk
        instance = super().create(request, *args, **kwargs)
        original = self.queryset.select_for_update().get(uid=instance.data["uid"])

        service = request.data["service"]
        operator = request.data["operator"]
        currency = request.data["currency"]
        msisdn = request.data["targetMSISDN"]
        productId = request.data["productId"]
        original.distributor_request = request.data
        fx_amount = 0

        """
        ********************************** **************** **********************************
                                               Verify Wallet and Balance 
        ********************************** **************** **********************************
        """
        try:
            if operator in [TFEMXN, TELEFONICA]:
                if request.data.get("currency") == "MXN":
                    request.data["currency"] = 'MXN' if request.user.is_mxn_wallet else 'USD'
                else:
                    request.data["currency"] = 'USD'

            user_wallet = self.validate(request.data, request.user)
            logger.info(f"Transaction {original.uid}: Validated wallet, amount={user_wallet.amount}")

        except ValidationError:
            update_error(
                error_code="-120008",
                error_message="balance not sufficient for Pouch(Wallet)",
                original_data=original,
            )
            return Response(original.distributor_response)

        except PermissionDenied:
            update_error(
                error_code="-160019",
                error_message="Invalid currency",
                original_data=original,
            )
            return Response(original.distributor_response)

        """
        ********************************** **************** **********************************
                                               Verify Operator and Product 
        ********************************** **************** **********************************
        """
        try:
            if operator == MXNPAN:
                prod = self.verify_product_telephonica(request, original)

            elif operator == MVNO:
                beId, product = get_msisdn_Info(original, original.msisdn)

                if beId in ["283", "271", "185", "246", "173", "156", "186"]:
                    original.opr = beId
                    operator = beId

                prod = self.verify_product_altan(request, original, product)

            elif operator == TFESV:
                prod = self.verify_product_tfesv(request, original)

            elif operator == TELEFONICA:
                prod = self.verify_product_tfemxn(request, original)

            elif operator == CLARO or ENTEL or BITEL or MOVISTAR:
                prod = self.verify_product_tisi(request, original)

            elif operator == LATAM:
                prod = self.verify_product_latam(request, original)

            elif operator == TELEFONICA_ISO:
                prod = self.verify_product_tel_iso(request, original)

            else:
                update_error(
                    error_code="-120041",
                    error_message="Provider not found for Vendor",
                    original_data=original,
                )
                return Response(original.distributor_response)

        except ValidationError:
            update_error(
                error_code="-120054",
                error_message="Product not found",
                original_data=original,
            )
            return Response(original.distributor_response, status=HTTP_200_OK)

        """
        ********************************** **************** **********************************
                                               Send QuerySubs Request
        ********************************** **************** **********************************
        """
        try:
            if operator == TFEMXN or operator == TELEFONICA:
                query_subs = sendRequestQuerySubs(original)

        except ValidationError as e:
            update_error(
                error_code=find_key_in_nested_object(e.args[0], 'code'),
                error_message=find_key_in_nested_object(e.args[0], 'message'),
                original_data=original
            )
            return Response(original.distributor_response, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            "message": "Query Subs completed successfully."
        }, status=status.HTTP_200_OK)

    def validate(self, data, user):
        with transaction.atomic():
            try:
                us = user.user_wallet.first().wallets.select_for_update().get(currency=data["currency"])
            except (Wallet.DoesNotExist, WalletCurrency.DoesNotExist):
                raise PermissionDenied("Invalid Currency or Wallet not found")

            transaction_amount = float(data["Amount"])

            if not user.anb and us.amount < transaction_amount:
                raise ValidationError("balance not sufficient for Pouch(Wallet)")

            if user.anb and user.negative_balance_limit is not None:
                post_transaction_balance = us.amount - transaction_amount
                max_negative_balance = abs(user.negative_balance_limit)

                if post_transaction_balance < -max_negative_balance:
                    raise ValidationError(
                        f"Transaction would exceed negative balance limit of {max_negative_balance}"
                    )
            return us

    def verify_product_tfemxn(self, request, original):
        try:
            return request.user.distd.get(
                pid__pdn=request.data['productId'],
                pid__Skuid=request.data['skuID']
            )
        except PC.DoesNotExist:
            update_error(
                error_code='-120054',
                error_message="Product not found",
                original_data=original
            )
            raise ValidationError(original.distributor_response)


class SimpleTransactionView(ModelViewSet):
    queryset = TransactionMxn.objects.all()
    serializer_class = TransactionCustomSerializer
    permission_classes = [AuthorizeDistributor]
    lookup_field = "uid"

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        data = request.data
        # Required fields
        sku_id = data.get("skuID")
        service = int(data.get("service"))
        amount = float(data.get("Amount"))
        msisdn = data.get("targetMSISDN")
        prod = data.get("productId")
        currency = data.get("currency")
        request.data["distributor"] = request.user.pk

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        tx = serializer.instance
        tx.distributor_request = request.data

        try:
            if not sku_id or service is None or amount is None or not msisdn:
                raise ValidationError({"error": "Missing required fields: skuID, service, Amount, or msisdn"})

            try:
                product = PC.objects.get(did=request.user, pid__Skuid=sku_id, pid__pdn=prod)
            except PC.DoesNotExist:
                raise ValidationError({"error": "Product not found"})

            if currency != product.pid.crn.prefix:
                raise ValidationError({"error": "Invalid Currency"})

            if int(service) != int(product.pid.pt):
                raise ValidationError({"error": "Service type mismatched"})

            amount = float(data.get("Amount", 0))

            if str(service) == "1":
                if float(data.get("Amount", 0)) != 0:
                    raise ValidationError({"error": "Plan service requires amount to be 0"})

                try:
                    amount = product.pid.price()
                except Exception:
                    raise ValidationError({"error": "Unable to calculate product price"})

            if int(service) == 2 and amount == 0:
                return Response({"error": "TopUp service requires amount greater than 0"}, status=400)

            user = request.user
            vendor = product.vid
            super_vendor = product.svid

            tx.pcrn = product.pid.crn.prefix
            tx.crn = currency
            tx.uc = "USD"
            tx.distributor = user
            tx.vendor = vendor
            tx.super_vendor = super_vendor
            tx.opr = "TELEFONICA"
            tx.ra = product.pid.price() if service == "1" else amount

            if service == 2 and currency == "MXN":
                er = self.currency_conversion(
                    "USD", "MXN"
                )
                amount = tx.ra / er
                tx.ra = amount
            else:
                amount

            try:
                sendRequestQuerySubs(tx)
            except ValidationError as e:
                update_error2(error_code=find_key_in_nested_object(e.args[0], 'code'),
                              error_message=find_key_in_nested_object(e.args[0], 'message'),
                              original_data=tx)
                return Response(tx.distributor_response)

            try:
                user_wallet = WalletCurrency.objects.select_for_update().get(wallet_id__user_id=user, currency="USD")
            except WalletCurrency.DoesNotExist:
                raise ValidationError({"error": "Wallet not found for user"})

            opening_balance = user_wallet.amount
            tx.opening_balance = opening_balance

            if opening_balance < amount:
                raise ValidationError({"error": "Balance not sufficient"})

            user_wallet.amount -= amount
            user_wallet.save()
            tx.closing_balance = user_wallet.amount
            tx.save()

            # tx.request_body = "{}"
            # tx.response = "{}"
            # tx.save()

            try:
                TfeMxn2Request(data=tx, original=tx, distributor=user_wallet, vendor=vendor,
                               vendor_wallet=vendor.user_wallet.first().wallets.get(currency=vendor.crn.prefix))
            except ValidationError as e:
                tx.status = "F"
                tx.response_message = str(e)
                tx.ended_at = timezone.now()
                tx.save()
                raise ValidationError({"error": "Vendor request failed"})

            tx.response_time = (timezone.now() - tx.created_at).total_seconds()
            serializer = self.get_serializer(instance=tx)
            tx.distributor_response = serializer.data
            tx.save()
            return Response(serializer.data, status=200)
        except ValidationError as e:
            update_error2(
                error_code="-120008",
                error_message=e.detail["error"],
                original_data=tx,
            )
            return Response(tx.distributor_response, status=400)

    def currency_conversion(self, from_crn, to_crn):
        td = exchange_rate_date()

        if from_crn == to_crn:
            return 1
        try:
            ex = ExchangeRate.objects.filter(
                fcn=from_crn, tcn=to_crn, **td
            ).last()
            return ex.tcr
        except ExchangeRate.DoesNotExist:
            raise ValidationError("Exchange Rate not found for currency")
