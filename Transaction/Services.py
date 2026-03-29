import random
from datetime import timedelta

from celery import shared_task
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from Authentication.models import User
from DistributorAPI.helper import find_sub_string_key_in_nested_object
from MasterData.models import MovieStarProducts
from Products.models import Product
from Balance.models import BundleFee
from Transaction.Serializer import TransactionSerializer
from Transaction.helper import (
    sendRequestTelephonica,
    convert_currency,
    sendRequestAltan,
    sendRequestWebhook,
    sendRequestTfesv, sendRequestTfeMxnTopup, sendRequestTfeMxnBolton, sendRequestTisi, sendLatamPayservice,
    currency_conversion, calculateAdminCommission, createTransactionId, sendRequestTelefonicaIso, update_error2,
    sendRequestTfeMxnTopup2
)
from Transaction.models import BlockedErrorResponse, Transaction
import logging

logger = logging.getLogger(__name__)


def getAdminUser():
    return User.objects.filter(is_superuser=True).first()


def telephonicaRequest(self, data, original, distributor, vendor, vendor_wallet):
    cnt = sendRequestTelephonica(data)
    data.response = original.response = cnt
    data.response_code = original.response_code = cnt.get("responseCode")
    data.response_message = original.response_message = cnt.get("responseMessage")
    response = cnt.get("responseMessage")
    res_data = cnt.get("data")
    prod = Product.objects.get(pdn=original.pid)
    if res_data:
        data.client_transid = original.client_transid = res_data.get("transactionId")
    original.request_body = data.request_body
    if cnt.get("responseCode") != "1":
        original.status = data.status = "F"
        # currtime = timezone.now().replace(microsecond=0, second=0)
        # lastOneMinute = [currtime - timedelta(minutes=1), currtime]
        # tn = Transaction.objects.filter(msisdn=data.msisdn, created_at__range=lastOneMinute)
        # if tn.count() >= 5:
        #     BlockNumber.objects.create(msisdn=data.msisdn, created_by=original.distributor)
        distributor.amount += original.ra
        distributor.save()
        vendor_wallet.amount -= convert_currency(
            original.pcrn, original.uc, original.ca
        )["to"]["amt"]
        vendor_wallet.save()
        tr = data.trans_id.replace("LT", "RV")
        data.trans_id = tr
        response_code = []
        response_message = []
        vendorResponse = cnt.get("VendorResponse")
        if vendorResponse:
            if len(vendorResponse) >= 1:
                for k in vendorResponse:
                    response_code.append(
                        k.get("VendorResponseCode")
                        if k.get("VendorResponseCode")
                        else ""
                    )
                    response_message.append(
                        k.get("VendorResponseMessage")
                        if k.get("VendorResponseMessage")
                        else ""
                    )
        data.vendor_response_msg = ",".join(response_message)
        data.vendor_response_code = ",".join(response_code)
        original.vendor_response_msg = ",".join(response_message)
        original.vendor_response_code = ",".join(response_code)
        data.closing_balance = original.closing_balance = distributor.amount
        if (
                cnt.get("responseCode") == "-140014"
                and "Dependent Api Expression evaluation fail" in response
                and not data.vendor_response_msg
        ):
            original.vendor_response_code = "1098800013"
            original.vendor_response_msg = (
                "Error message Number Either In Pre Activation Mode or Suspended"
            )
            data.vendor_response_msg = original.vendor_response_msg
            data.vendor_response_code = original.vendor_response_code
        errors = BlockedErrorResponse.objects.filter(error_codes__in=response_code)
        if errors:
            self.save_if_msisdn_error(
                data.msisdn, data.vendor_response_msg, data.vendor_response_code
            )
    elif cnt.get("responseCode") == "1":
        response_code = ""
        vendorResponse = cnt.get("VendorResponse")
        if len(vendorResponse) > 1:
            for k in vendorResponse:
                response_code += k.get("VendorTransactionId") + ","
        else:
            response_code = vendorResponse[0]["VendorTransactionId"]
        original.ven_transid = data.ven_transid = response_code
        original.status = data.status = "S"
        data.vendor_response_msg = original.vendor_response_msg = "Success"
        data.vendor_response_code = original.vendor_response_code = "1"
        """
            ***************************** Vendor Distribution Calculation *****************************
        """
        success_transaction(
            prod=prod,
            vendor=vendor,
            data=data,
            distributor=distributor,
            original=original,
        )


def altanRequest(request, data, original, distributor, vendor, vendor_wallet):
    cnt = sendRequestAltan(data)
    data.response = original.response = cnt
    data.response_code = cnt.get("order")
    res_data = cnt.get("order")
    prod = Product.objects.get(pdn=original.pid)

    if res_data:
        data.client_transid = original.client_transid = res_data.get("id")

    original.request_body = data.request_body

    if cnt.get("errorCode"):
        original.status = data.status = "F"
        distributor.amount += original.ra
        distributor.save()

        try:
            vendor_wallet.amount -= convert_currency(
                original.pcrn, original.uc, original.ca
            )
            vendor_wallet.save()
        except Exception as e:
            logger.error(f"Currency conversion failed for vendor wallet adjustment: {e}")

        vendorResponse = cnt.get("description")
        data.vendor_response_msg = vendorResponse
        data.vendor_response_code = cnt.get("errorCode")
        original.vendor_response_msg = vendorResponse
        original.vendor_response_code = cnt.get("errorCode")
        data.closing_balance = original.closing_balance = distributor.amount

    else:
        response_code = cnt.get("order")
        original.ven_transid = data.ven_transid = response_code.get("id")
        original.status = data.status = "S"
        data.vendor_response_msg = original.vendor_response_msg = "Success"
        data.vendor_response_code = original.vendor_response_code = "1"
        data.response_code = original.response_code = "1"
        data.effect_date = original.effect_date = cnt.get("effectiveDate")

        """
            ***************************** Vendor Distribution Calculation *****************************
        """
        req_currency = request.data.get("currency", "USD")

        if req_currency == "MXN" and request.user.is_mxn_wallet:
            success_transaction2(request=request, prod=prod, vendor=vendor, data=data, distributor=distributor,
                                 original=original)
        else:
            success_transaction(request=request, prod=prod, vendor=vendor, data=data, distributor=distributor,
                                original=original)
        sendRequestWebhook(data)
        original.webhook = data.webhook

    original.distributor_response = TransactionSerializer(instance=original).data
    data.ended_at = original.ended_at = timezone.now()
    response_time = data.ended_at - data.created_at
    data.response_time = original.response_time = response_time.total_seconds()
    data.save()
    # original.save()


def elsvRequest(request, data, original, distributor, vendor, vendor_wallet):
    if data.st == 1:
        cnt = sendRequestTfesv(original, "650300")
    else:
        cnt = sendRequestTfesv(original, "350000")
    data.response = original.response = cnt
    data.response_code = cnt.get('39')
    res_data = cnt.get("order")
    prod = Product.objects.get(pdn=original.pid)
    if res_data:
        data.client_transid = original.client_transid = res_data.get("id")
    original.request_body = data.request_body
    if cnt.get('39') != "00":
        original.status = data.status = 'F'
        distributor.amount += original.ra
        distributor.save()
        vendor_wallet.amount -= convert_currency(original.pcrn, original.uc,
                                                 original.ca)["to"]["amt"]
        vendor_wallet.save()
        vendorResponse = cnt.get('40')
        data.vendor_response_msg = vendorResponse
        data.vendor_response_code = cnt.get('39')
        original.vendor_response_msg = vendorResponse
        original.vendor_response_code = cnt.get('39')
        data.closing_balance = original.closing_balance = distributor.amount
    else:
        original.ven_transid = data.ven_transid = cnt.get("62")
        original.status = data.status = 'S'
        data.vendor_response_msg = original.vendor_response_msg = "Success"
        data.vendor_response_code = original.vendor_response_code = cnt.get('39')
        data.response_code = original.response_code = "1"
        '''
            ***************************** Vendor Distribution Calculation *****************************
        '''
        req_currency = request.data.get("currency", "USD")

        if req_currency == "MXN" and request.user.is_mxn_wallet:
            success_transaction2(request=request, prod=prod, vendor=vendor, data=data, distributor=distributor,
                                 original=original)
        else:
            success_transaction(request=request, prod=prod, vendor=vendor, data=data, distributor=distributor,
                                original=original)


def generate_unique_ven_transid():
    while True:
        ven_transid = str(random.randint(10 ** 11, 10 ** 12 - 1))
        if not Transaction.objects.filter(ven_transid=ven_transid).exists():
            return ven_transid


def TfeMxnRequest(data, original, distributor, vendor, vendor_wallet):
    currency = original.crn
    adminUser = getAdminUser()
    ad = adminUser.user_wallet.get(wallet_name="COMMISSION").wallets.get(
        currency=adminUser.crn.prefix
    )
    is_flag = False
    admin_commission = 0
    admin_cmn = 0
    if data.st != 1:
        cnt = sendRequestTfeMxnTopup(data)
    else:
        er = currency_conversion("USD", "MXN")
        product = MovieStarProducts.objects.filter(skuId=original.sid)
        if product.exists():
            product = product.first()
            is_flag = True
            price = convert_currency(original.crn, product.currency.prefix, data.ra)
            admin_commission = price["to"]["amt"] - product.price
            admin_cmn = admin_commission / er
            data.amt -= admin_cmn
            data.fm = original.fm = admin_cmn
            data.ra = original.ra = admin_cmn + data.amt
            cnt = sendRequestTfeMxnTopup(data)
        else:
            cnt = sendRequestTfeMxnBolton(data)

    original.request_body = data.request_body
    original.response = data.response
    data.response_code = find_sub_string_key_in_nested_object(cnt, ':opCost')
    res_data = find_sub_string_key_in_nested_object(cnt, ":opId")
    prod = Product.objects.get(pdn=original.pid)
    if res_data:
        data.client_transid = original.client_transid = res_data

    original.request_body = data.request_body

    if data.st == 1:
        response_code = find_sub_string_key_in_nested_object(find_sub_string_key_in_nested_object(cnt, ':opCost'),
                                                             '#text')
    else:
        response_code = find_sub_string_key_in_nested_object(find_sub_string_key_in_nested_object(cnt, ':cost'),
                                                             ":exponent")

    if data.st != 1 or is_flag:
        operationId = find_sub_string_key_in_nested_object(cnt, ":operationId")

        if operationId:
            ven_transid = generate_unique_ven_transid()
            original.ven_transid = data.ven_transid = ven_transid
            original.telefonica_transid = data.telefonica_transid = operationId
            original.status = data.status = 'S'
            data.vendor_response_msg = original.vendor_response_msg = "Success"
            data.vendor_response_code = original.vendor_response_code = "0"
            data.vendor_response = original.vendor_response = response_code
            data.response_code = original.response_code = "1"
        else:
            if is_flag:
                ad.amount -= admin_cmn
                ad.save()
            original.status = data.status = 'F'
            distributor.amount += original.ra
            distributor.save()
            vendor_wallet.amount -= convert_currency(original.pcrn, original.uc, original.ca)["to"]["amt"]
            vendor_wallet.save()

            vendorResponse = (find_sub_string_key_in_nested_object(cnt, ':text') or
                              find_sub_string_key_in_nested_object(cnt, 'ns0:text'))
            data.vendor_response_msg = vendorResponse
            data.vendor_response_code = find_sub_string_key_in_nested_object(cnt, ':exceptionId') or \
                                        find_sub_string_key_in_nested_object(cnt, 'ns0:exceptionId')
            original.vendor_response_msg = data.vendor_response_msg
            original.vendor_response_code = data.vendor_response_code

            data.closing_balance = original.closing_balance = distributor.amount
    else:
        if response_code != "0":
            if is_flag:
                ad.amount -= admin_cmn
                ad.save()
            original.status = data.status = 'F'
            distributor.amount += original.ra
            distributor.save()
            vendor_wallet.amount -= convert_currency(original.pcrn, original.uc, original.ca)["to"]["amt"]
            vendor_wallet.save()

            vendorResponse = (find_sub_string_key_in_nested_object(cnt, ':text') or
                              find_sub_string_key_in_nested_object(cnt, 'ns0:text'))
            data.vendor_response_msg = vendorResponse
            data.vendor_response_code = find_sub_string_key_in_nested_object(cnt, ':exceptionId') or \
                                        find_sub_string_key_in_nested_object(cnt, 'ns0:exceptionId')
            original.vendor_response_msg = data.vendor_response_msg
            original.vendor_response_code = data.vendor_response_code

            data.closing_balance = original.closing_balance = distributor.amount
            return
        else:
            ven_transid = generate_unique_ven_transid()
            original.ven_transid = data.ven_transid = ven_transid
            original.telefonica_transid = data.telefonica_transid = find_sub_string_key_in_nested_object(cnt, ":opId")
            original.status = data.status = 'S'
            data.vendor_response_msg = original.vendor_response_msg = "Success"
            data.vendor_response_code = original.vendor_response_code = response_code
            data.vendor_response = original.vendor_response = response_code
            data.response_code = original.response_code = "1"

    ''' ***************************** Vendor Distribution Calculation ***************************** '''

    if currency == "MXN" and original.distributor.is_mxn_wallet:
        success_transaction2(prod=prod, vendor=vendor, data=data, distributor=distributor,
                             original=original)
    else:
        success_transaction(prod=prod, vendor=vendor, data=data, distributor=distributor,
                            original=original)


def TfeMxn2Request(data, original, distributor, vendor, vendor_wallet):
    """
    Handles TFEMXN request. No internal calculation, only calls external API and saves status.
    """
    try:
        if data.st == 1:
            cnt = sendRequestTfeMxnBolton(data)
        else:
            cnt = sendRequestTfeMxnTopup2(data)

        # Save API payloads
        original.request_body = data.request_body
        original.response = data.response

        # Extract IDs
        operation_id = find_sub_string_key_in_nested_object(cnt, ":operationId") if data.st == 2 else \
            find_sub_string_key_in_nested_object(cnt, ":opId")
        response_code = find_sub_string_key_in_nested_object(find_sub_string_key_in_nested_object(cnt, ":opCost"),
                                                             '#text') if data.st == 1 else \
            find_sub_string_key_in_nested_object(find_sub_string_key_in_nested_object(cnt, ":cost"), ":exponent")

        if operation_id:
            ven_transid = generate_unique_ven_transid()
            original.ven_transid = data.ven_transid = ven_transid
            original.telefonica_transid = data.telefonica_transid = operation_id
            original.status = data.status = "S"
            data.vendor_response_msg = original.vendor_response_msg = "Success"
            data.vendor_response = original.vendor_response = response_code
            data.vendor_response_code = original.vendor_response_code = "0"
            data.response_code = original.response_code = "1"

        else:
            original.status = data.status = "F"
            # distributor.amount += original.amt
            # distributor.save()
            data.vendor_response_msg = original.vendor_response_msg = (
                    find_sub_string_key_in_nested_object(cnt, ":text") or
                    find_sub_string_key_in_nested_object(cnt, "ns0:text") or
                    "Vendor Error"
            )
            data.vendor_response_code = original.vendor_response_code = (
                    find_sub_string_key_in_nested_object(cnt, ":exceptionId") or
                    find_sub_string_key_in_nested_object(cnt, "ns0:exceptionId") or
                    "999"
            )
            # data.closing_balance = original.closing_balance = distributor.amount

        original.save()
        data.save()
    except ValidationError as e:
        update_error2(
            error_code="-120008",
            error_message=e.detail["error"],
            original_data=original,
        )


def TfeTisiRequest(request, data, original, distributor, vendor, vendor_wallet):
    adminUser = getAdminUser()
    ad = adminUser.user_wallet.get(wallet_name="COMMISSION").wallets.get(
        currency=adminUser.crn.prefix
    )
    is_flag = False
    admin_commission = 0
    admin_cmn = 0
    if data.st != 1:
        cnt = sendRequestTisi(data)
    else:
        er = currency_conversion(
            "USD", "PEN"
        )
        product = MovieStarProducts.objects.filter(skuId=original.sid)
        if product.exists():
            product = product.first()
            is_flag = True
            price = convert_currency(original.crn, product.currency.prefix, data.ra)
            admin_commission = price["to"]["amt"] - product.price
            admin_cmn = admin_commission / er
            data.amt -= admin_cmn
            data.fm = original.fm = admin_cmn
            data.ra = original.ra = admin_cmn + data.amt
            cnt = sendRequestTisi(data)
            data.response = original.response = cnt
            data.response_code = cnt.get('codigo')
            res_data = cnt.get('codigo')
            prod = Product.objects.get(pdn=original.pid)
            if res_data:
                data.client_transid = original.client_transid = res_data
            original.request_body = data.request_body
            if cnt.get('codigo') != "00":
                original.status = data.status = 'F'
                distributor.amount += original.ra
                distributor.save()
                vendor_wallet.amount -= convert_currency(original.pcrn, original.uc,
                                                         original.ca)["to"]["amt"]
                vendor_wallet.save()
                vendorResponse = cnt.get('mensaje')
                data.vendor_response_msg = vendorResponse
                data.vendor_response_code = cnt.get('codigo')
                original.vendor_response_msg = vendorResponse
                original.vendor_response_code = cnt.get('codigo')
                data.closing_balance = original.closing_balance = distributor.amount
            else:
                response_code = cnt.get('nro_transaccion')
                original.ven_transid = data.ven_transid = response_code
                original.status = data.status = 'S'
                data.vendor_response_msg = original.vendor_response_msg = "Success"
                data.vendor_response_code = original.vendor_response_code = "0"
                data.response_code = original.response_code = "1"
                '''
                    ***************************** Vendor Distribution Calculation *****************************
                '''
                req_currency = request.data.get("currency", "USD")

                if req_currency == "MXN" and request.user.is_mxn_wallet:
                    success_transaction2(request=request, prod=prod, vendor=vendor, data=data, distributor=distributor,
                                         original=original)
                else:
                    success_transaction(request=request, prod=prod, vendor=vendor, data=data, distributor=distributor,
                                        original=original)


def LatamRequest(request, data, original, distributor, vendor, vendor_wallet):
    cnt = sendLatamPayservice(data)
    data.response = original.response = cnt
    data.response_code = cnt.get('code')
    res_data = cnt.get('code')
    prod = Product.objects.get(pdn=original.pid)
    if res_data:
        data.client_transid = original.client_transid = res_data
    original.request_body = data.request_body
    if cnt.get('code') != 200:
        original.status = data.status = 'F'
        distributor.amount += original.ra
        distributor.save()
        vendor_wallet.amount -= convert_currency(original.pcrn, original.uc,
                                                 original.ca)["to"]["amt"]
        vendor_wallet.save()
        vendorResponse = cnt.get('message')
        data.vendor_response_msg = vendorResponse
        data.vendor_response_code = cnt.get('code')
        original.vendor_response_msg = vendorResponse
        original.vendor_response_code = cnt.get('code')
        data.closing_balance = original.closing_balance = distributor.amount
    else:
        response_code = cnt.get('code')
        original.ven_transid = data.ven_transid = response_code
        original.status = data.status = 'S'
        data.vendor_response_msg = original.vendor_response_msg = "Success"
        data.vendor_response_code = original.vendor_response_code = "1"
        data.response_code = original.response_code = "1"
        '''
            ***************************** Vendor Distribution Calculation *****************************
        '''
        req_currency = request.data.get("currency", "USD")

        if req_currency == "MXN" and request.user.is_mxn_wallet:
            success_transaction2(request=request, prod=prod, vendor=vendor, data=data, distributor=distributor,
                                 original=original)
        else:
            success_transaction(request=request, prod=prod, vendor=vendor, data=data, distributor=distributor,
                                original=original)


def TelefonicaIsoRequest(request, data, original, distributor, vendor, vendor_wallet):
    if data.st == 1:
        cnt = sendRequestTelefonicaIso(original, "650300")
    else:
        cnt = sendRequestTelefonicaIso(original, "350000")
    data.response = original.response = cnt
    data.response_code = cnt.get('39')
    res_data = cnt.get("order")
    prod = Product.objects.get(pdn=original.pid)
    if res_data:
        data.client_transid = original.client_transid = res_data.get("id")
    original.request_body = data.request_body
    if cnt.get('39') != "00":
        original.status = data.status = 'F'
        distributor.amount += original.ra
        distributor.save()
        vendor_wallet.amount -= convert_currency(original.pcrn, original.uc,
                                                 original.ca)["to"]["amt"]
        vendor_wallet.save()
        vendorResponse = cnt.get('40')
        data.vendor_response_msg = vendorResponse
        data.vendor_response_code = cnt.get('39')
        original.vendor_response_msg = vendorResponse
        original.vendor_response_code = cnt.get('39')
        data.closing_balance = original.closing_balance = distributor.amount
    else:
        original.ven_transid = data.ven_transid = cnt.get("62")
        original.status = data.status = 'S'
        data.vendor_response_msg = original.vendor_response_msg = "Success"
        data.vendor_response_code = original.vendor_response_code = cnt.get('39')
        data.response_code = original.response_code = "1"
        '''
            ***************************** Vendor Distribution Calculation *****************************
        '''
        req_currency = request.data.get("currency", "USD")

        if req_currency == "MXN" and request.user.is_mxn_wallet:
            success_transaction2(request=request, prod=prod, vendor=vendor, data=data, distributor=distributor,
                                 original=original)
        else:
            success_transaction(request=request, prod=prod, vendor=vendor, data=data, distributor=distributor,
                                original=original)


def success_transaction(prod, vendor, data, distributor, original):
    adminUser = getAdminUser()
    amt = prod.amt if prod.pt == 1 else original.daam
    prfa = convert_currency(prod.crn.prefix, adminUser.crn.prefix, amt)
    adminamount = calculateAdminCommission(vendor, original.vaam, original.st)
    adminamount -= data.cm
    distributor.amount += data.cm
    distributor.save()
    calc = convert_currency(vendor.crn.prefix, adminUser.crn.prefix, adminamount)
    admin = calc["to"]
    ad = adminUser.user_wallet.get(wallet_name="COMMISSION").wallets.get(
        currency=admin["crn"]
    )
    adfx = adminUser.user_wallet.get(wallet_name="FX_MARGIN").wallets.get(
        currency=admin["crn"]
    )
    adtx = adminUser.user_wallet.get(wallet_name="TX_MARGIN").wallets.get(
        currency=admin["crn"]
    )

    lat_dist_wallet = adminUser.user_wallet.get(wallet_name="LAT DIST WALLET").wallets.get(
        currency=admin["crn"]
    )
    cc = convert_currency(prod.crn.prefix, adminUser.crn.prefix, prod.bundle_fee)
    bfee = BundleFee(
        fee=cc["to"]["amt"],
        product_crn=cc["to"]["crn"],
        trans_id=original.trans_id,
        created_by=adminUser,
    )
    bfee.save()

    # Initialize to 0.0 if None
    adfx.amount = adfx.amount or 0.0
    adtx.amount = adtx.amount or 0.0
    ad.amount = ad.amount or 0.0
    data.acm = original.acm = admin["amt"]
    data.closing_balance = original.closing_balance = distributor.amount

    data.opening_balance_fx = original.opening_balance_fx = adfx.amount
    data.opening_balance_tx = original.opening_balance_tx = adtx.amount

    adfx.amount += data.fm
    adtx.amount += data.tx

    data.closing_balance_fx = original.closing_balance_fx = adfx.amount
    data.closing_balance_tx = original.closing_balance_tx = adtx.amount

    data.opening_balance_adm_cm = original.opening_balance_adm_cm = ad.amount
    ad.amount += adminamount
    data.closing_balance_adm_cm = original.closing_balance_adm_cm = ad.amount

    adfx.save()
    adtx.save()
    ad.save()

    data.opening_balance_adm_wall = original.opening_balance_adm_wall = lat_dist_wallet.amount
    lat_dist_wallet.amount = lat_dist_wallet.amount or 0.0
    lat_dist_wallet.amount -= data.ra - (data.fm + data.tx + bfee.fee)
    data.closing_balance_adm_wall = original.closing_balance_adm_wall = lat_dist_wallet.amount

    lat_dist_wallet.save()
    data.save()
    original.save()


def success_transaction2(prod, vendor, data, distributor, original):
    adminUser = getAdminUser()
    er = currency_conversion(
        "USD", "MXN"
    )
    currency = original.crn

    if currency == "MXN" and original.distributor.is_mxn_wallet:
        amt = prod.amt if prod.pt == 1 else (original.daam * er)
    else:
        amt = prod.amt if prod.pt == 1 else original.daam
    prfa = convert_currency(prod.crn.prefix, adminUser.crn.prefix, amt)
    distributor.amount += data.cm
    distributor.save()
    adminamount = calculateAdminCommission(vendor, original.vaam, original.st)

    if currency == "MXN" and original.distributor.is_mxn_wallet:
        adminamount -= (data.cm / er)
    else:
        adminamount -= data.cm
    calc = convert_currency(vendor.crn.prefix, adminUser.crn.prefix, adminamount)
    admin = calc["to"]
    ad = adminUser.user_wallet.get(wallet_name="COMMISSION").wallets.get(
        currency=admin["crn"]
    )
    adfx = adminUser.user_wallet.get(wallet_name="FX_MARGIN").wallets.get(
        currency=admin["crn"]
    )
    adtx = adminUser.user_wallet.get(wallet_name="TX_MARGIN").wallets.get(
        currency=admin["crn"]
    )

    lat_dist_wallet = adminUser.user_wallet.get(wallet_name="LAT DIST WALLET").wallets.get(
        currency=admin["crn"]
    )
    cc = convert_currency(prod.crn.prefix, adminUser.crn.prefix, prod.bundle_fee)
    bfee = BundleFee(
        fee=cc["to"]["amt"],
        product_crn=cc["to"]["crn"],
        trans_id=original.trans_id,
        created_by=adminUser,
    )
    bfee.save()

    # Initialize to 0.0 if None
    adfx.amount = adfx.amount or 0.0
    adtx.amount = adtx.amount or 0.0
    ad.amount = ad.amount or 0.0
    data.acm = original.acm = admin["amt"]
    data.closing_balance = original.closing_balance = distributor.amount

    data.opening_balance_fx = original.opening_balance_fx = adfx.amount
    data.opening_balance_tx = original.opening_balance_tx = adtx.amount

    adfx.amount += data.fm
    adtx.amount += data.tx

    data.closing_balance_fx = original.closing_balance_fx = adfx.amount
    data.closing_balance_tx = original.closing_balance_tx = adtx.amount

    data.opening_balance_adm_cm = original.opening_balance_adm_cm = ad.amount
    ad.amount += adminamount
    data.closing_balance_adm_cm = original.closing_balance_adm_cm = ad.amount

    adfx.save()
    adtx.save()
    ad.save()

    data.opening_balance_adm_wall = original.opening_balance_adm_wall = lat_dist_wallet.amount
    lat_dist_wallet.amount = lat_dist_wallet.amount or 0.0
    lat_dist_wallet.amount -= data.ra - (data.fm + data.tx + bfee.fee)
    data.closing_balance_adm_wall = original.closing_balance_adm_wall = lat_dist_wallet.amount

    lat_dist_wallet.save()
    data.save()
    original.save()
