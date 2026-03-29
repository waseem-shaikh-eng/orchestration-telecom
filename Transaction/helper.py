import json
import math
import uuid
from datetime import datetime, timedelta
from django.utils import timezone
import hashlib
import requests
from regex import regex
from Authentication.models import User
from DistributorAPI.Constant import MVNO, TELEFONICA, WEBHOOK, TFESV, TFEMXN_T, TFEMXN_B, TFEMXN_Q, TISI_DEBT, \
    MXNPAN, LATAM_PAYOUT, LATAM_PAYIN, LATAM_PAYSERVICE
from Balance.models import ExchangeRate
from DistributorAPI.helper import exchange_rate_date, find_key_in_nested_object
from MasterData.models import MovieStarProducts
from Products.models import Product
from Products.views import external_login
from .Serializer import TransactionSerializer, TransactionCustomSerializer
from .models import TransactionAPI, Transaction
from rest_framework.exceptions import ValidationError
import xmltodict
import random
import string


def generate_random_string(length):
    characters = string.ascii_letters + string.digits  # a-zA-Z0-9
    return ''.join(random.choice(characters) for _ in range(length))


def createTransactionId():
    obj = Transaction.objects.filter(trans_id__contains="LT").last()
    if obj:
        trans_id = obj.trans_id
        tr = regex.sub("[A-Za-z]", "", trans_id)
        tr = int(tr) + 1
        new = f"LT{tr}"
        return new
    return "LT123456"


def GetTokenBalance():
    tx = TransactionAPI.objects.get(operator=TELEFONICA)
    balance = {}
    data = {"data": {"userAccountData": {"userAccountIdentifier": "latcomtest"}}}
    re = requests.post(
        f"{tx.requests_url}/getBalance",
        json=data,
        headers={
            "Authorization": f"Bearer {tx.token}",
            "Content-type": "application/json",
        },
    )
    da = json.loads(re.content.decode("utf-8"))
    for bal in da["data"].get("balanceData"):
        balance[bal["pouchExternalId"]] = bal["AvailableBalanceInMajor"]
    return balance


def sendRequestTelephonica(instance):
    try:
        tx = TransactionAPI.objects.get(operator=MXNPAN)
        body = tx.body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({"operator": "Operator doesnot exist"})
    body = body.replace(
        "<SUBSCRIBEBOLTON>", "SUBSCRIBEBOLTON" if instance.st == 1 else "TOPUP"
    )
    if instance.st == 1:
        pro = Product.objects.get(pdn=instance.pid)
        body = body.replace("<BOLTON_18_USD>", pro.alias_name)
    else:
        body = body.replace("<BOLTON_18_USD>", "TOPUP")

    body = body.replace("<MSISDN>", instance.msisdn)
    body = body.replace("<CRN>", instance.vc)
    body = body.replace("<SKUID>", instance.sid)
    body = body.replace("<AMOUNT>", str(instance.amt))
    data = json.loads(body)
    instance.request_body = body
    re = requests.post(
        f"{tx.requests_url}/topup",
        json=data,
        headers={
            "Authorization": f"Bearer {tx.token}",
            "Content-type": "application/json",
        },
    )
    if re.status_code == 200:
        return json.loads(re.content.decode("utf-8"))
    else:
        raise ValidationError(re.content)


def sendRequestAltan(instance):
    try:
        tx = TransactionAPI.objects.get(operator=instance.opr)
        body = tx.body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({"operator": "Operator doesnot exist"})
    body = body.replace("<MSISDN>", instance.msisdn)
    body = body.replace("<OFFERINGS>", instance.sid)
    data = json.loads(body)
    instance.request_body = body
    re = requests.post(
        f"{tx.requests_url}/products/purchase",
        json=data,
        headers={
            "Authorization": f"Bearer {tx.token}",
            "Content-type": "application/json",
        },
    )
    return json.loads(re.content.decode("utf-8"))


def sendRequestWebhook(instance):
    formatted_date = timezone.localtime(instance.created_at).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
    parsed_date = datetime.strptime(formatted_date, '%Y-%m-%d %H:%M:%S.%f')
    new_date = parsed_date + timedelta(hours=-1)
    formatted_date_plus_5 = new_date.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
    try:
        tx = TransactionAPI.objects.get(operator=WEBHOOK)
        body = tx.body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({"operator": "Operator doesnot exist"})

    body = body.replace("<ORDERID>", instance.ven_transid)
    body = body.replace("<OFFERINGS>", instance.sid)
    body = body.replace("<AMOUNT>", str(int(instance.amt)))
    body = body.replace("<MSISDN>", instance.msisdn)
    body = body.replace("<DATE>", str(formatted_date_plus_5))
    body = body.replace("<folio>", str(instance.trans_id))
    data = json.loads(body)
    instance.request_body = body
    re = requests.post(
        f"{tx.requests_url}/send-purchase",
        json=data,
        headers={
            "Authorization": "Basic YWRtaW46YWRtaW4y",
            "Content-type": "application/json",
        },
    )
    if re.status_code == 200:
        instance.webhook = True
        instance.save()
    return json.loads(re.content.decode("utf-8"))


def get_msisdn_Info(req, msisdn):
    altan = TransactionAPI.objects.get(operator=MVNO)
    re = requests.get(
        f"{altan.requests_url}/subscribers/msisdnInformation?msisdn={msisdn}",
        headers={
            "Authorization": f"Bearer {altan.token}",
            "Content-type": "application/json",
        },
    )
    res = re.json()
    if re.status_code == 200:
        responseMsisdn = res["responseMsisdn"]
        beId = responseMsisdn["information"]["beId"]
        product = responseMsisdn["information"]["product"]
        return beId, product
    else:
        req.status = "F"
        req.vendor_response_code = res["errorCode"]
        req.vendor_response_msg = res["description"]
        req.distributor_response = TransactionSerializer(instance=req).data
        raise ValidationError(req.distributor_response)


def get_msisdn_Info_for_latsv(req):
    altan = TransactionAPI.objects.get(operator=TFESV)
    res = sendRequestTfesv(req, processing_code="100000")
    if res.get('39') == "00":
        return True
    else:
        req.status = 'F'
        req.response_code = res['39']
        req.distributor_response = TransactionSerializer(instance=req).data
        raise ValidationError(req.distributor_response)


def calculateAmount(amount, fx):
    return float(amount) * (fx / 100)


def convert_currency(from_crn: str, to_crn: str, amount):
    td = exchange_rate_date()
    if from_crn.upper() == to_crn.upper():
        return {
            "from": {"amt": amount, "crn": from_crn},
            "to": {"amt": amount, "crn": to_crn},
        }
    ex = ExchangeRate.objects.filter(
        fcn__icontains=from_crn, tcn__icontains=to_crn, **td
    ).last()
    if ex:
        total = ex.tcr * float(amount)
        return {
            "from": {"amt": amount, "crn": from_crn, "cr": ex.tcr},
            "to": {"amt": total, "crn": to_crn},
        }
    else:
        raise ValidationError({"message": "Currency exchange rate not found"})


def currency_conversion(from_crn, to_crn):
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


def update_error(error_code, error_message, original_data):
    original_data.vendor_response_code = error_code
    original_data.vendor_response_msg = error_message
    original_data.status = "F"
    original_data.distributor_response = TransactionSerializer(
        instance=original_data
    ).data
    original_data.save()


def update_error2(error_code, error_message, original_data):
    original_data.vendor_response_code = error_code
    original_data.vendor_response_msg = error_message
    original_data.status = "F"
    original_data.response_time = (timezone.now() - original_data.created_at).total_seconds()
    original_data.distributor_response = TransactionCustomSerializer(
        instance=original_data
    ).data
    original_data.save()


def convertDecimalToString(amount):
    decimal = "000000000000"
    dec = str(amount).split(".")
    if len(dec) == 2:
        dec = len(dec[-1])
    else:
        dec = 2
    amount = str(amount).replace(".", "")
    n = len(amount)
    decimal = decimal[dec:-n] + amount + ("0" * dec)
    return decimal


def sendRequestTfesv(instance, processing_code="350000"):
    try:
        tx = TransactionAPI.objects.get(operator=instance.opr)
        body = tx.body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({'operator': 'Operator doesnot exist'})
    # body = body.replace("<MessageTypeID>", "")
    body = body.replace("<SubscriberNumber>", str(instance.msisdn))
    body = body.replace("<ProcessingCode>", processing_code)
    body = body.replace("<TransactionAmount>", convertDecimalToString(instance.ra))
    body = body.replace("<PackageCode>", str(instance.sid))
    # body = body.replace("<SystemTraceAuditNumber>", "")
    body = body.replace("<TransactionTime>", str(timezone.now().time().strftime("%H%M%S")))
    body = body.replace("<TransactionDate>", str(timezone.now().date().strftime("%m%d")))
    # body = body.replace("<NetworkInternationalid>", "")
    # body = body.replace("<TerminalId>", "")
    # body = body.replace("<MerchantID>", "")
    instance.request_body = body
    instance.save()
    re = requests.post(f"{tx.requests_url}/hello", data=body,
                       headers={"Content-type": "application/text"})
    return json.loads(re.content.decode('utf-8'))


def sendRequestTelefonicaIso(instance, processing_code="350000"):
    try:
        tx = TransactionAPI.objects.get(operator=instance.opr)
        body = tx.body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({'operator': 'Operator doesnot exist'})
    # body = body.replace("<MessageTypeID>", "")
    body = body.replace("<SubscriberNumber>", str(instance.msisdn))
    body = body.replace("<ProcessingCode>", processing_code)
    body = body.replace("<TransactionAmount>", convertDecimalToString(instance.ra))
    body = body.replace("<PackageCode>", str(instance.sid))
    # body = body.replace("<SystemTraceAuditNumber>", "")
    body = body.replace("<TransactionTime>", str(timezone.now().time().strftime("%H%M%S")))
    body = body.replace("<TransactionDate>", str(timezone.now().date().strftime("%m%d")))
    # body = body.replace("<NetworkInternationalid>", "")
    # body = body.replace("<TerminalId>", "")
    # body = body.replace("<MerchantID>", "")
    instance.request_body = body
    instance.save()
    re = requests.post(f"{tx.requests_url}/hello", data=body,
                       headers={"Content-type": "application/text"})
    return json.loads(re.content.decode('utf-8'))


def sendRequestQuerySubs(instance):
    req = {}
    resp = {}
    try:
        tx = TransactionAPI.objects.get(operator=TFEMXN_Q)
        body = tx.body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({'operator': 'Operator doesnot exist'})
    body = body.replace("[MSISDN]", str(instance.msisdn))
    # crn_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    timestamp_suffix = timezone.now().strftime("%y%m%d%H%M%S")
    body = body.replace("[crntime]", timestamp_suffix)
    re = requests.post(f"{tx.requests_url}/tfemexico", data=str(body),
                       headers={"Content-type": "application/text"})
    xml_api_res = re.content.decode('utf-8')
    req[TFEMXN_Q] = body
    resp[TFEMXN_Q] = xml_api_res
    instance.request_body = json.dumps(req)
    instance.response = json.dumps(resp)
    instance.save()
    res = xmltodict.parse(xml_api_res)
    state = find_key_in_nested_object(res, 'v1:state')
    substate = find_key_in_nested_object(res, 'v1:substate')
    exceptionAppCode = find_key_in_nested_object(res, 'ns2:exceptionAppCode')
    exceptionAppMessage = find_key_in_nested_object(res, 'ns2:exceptionAppMessage')
    exceptionAppCode2 = find_key_in_nested_object(res, 'ns3:exceptionAppCode')
    exceptionAppMessage2 = find_key_in_nested_object(res, 'ns3:exceptionAppMessage')

    if substate:
        return
    else:
        requests.status = "F"
        appCode = exceptionAppCode or exceptionAppCode2
        appMessage = exceptionAppMessage or exceptionAppMessage2
        requests.vendor_response_code = appCode
        requests.vendor_response_msg = appMessage
        raise ValidationError({"code": appCode, "message": appMessage})


def sendRequestTfeMxnTopup(instance):
    req = json.loads(instance.request_body)
    resp = json.loads(instance.response)
    ca = convert_currency("USD", "MXN", instance.amt)
    is_flag = False
    product = MovieStarProducts.objects.filter(skuId=instance.sid)
    if product.exists():
        product = product.first()
        is_flag = True
        ca = convert_currency("USD", "MXN", instance.vaam)
        ca['to']['amt'] = round(ca['to']['amt'])

    try:
        tx = TransactionAPI.objects.get(operator=TFEMXN_T)
        body = tx.body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({'operator': 'Operator does not exist'})

    # formatted_time = timezone.now().strftime("%Y-%m-%d-%H-%M-%S-%f")
    body = body.replace("[execId]", str(instance.uid))
    body = body.replace("[MSISDN]", str(instance.msisdn))
    # crn_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    timestamp_suffix = timezone.now().strftime("%y%m%d%H%M%S")
    body = body.replace("[crntime]", timestamp_suffix)

    if "BCD" in instance.pid:
        rounded_amount = math.floor(ca["to"]["amt"])
    else:
        rounded_amount = math.ceil(ca["to"]["amt"])

    body = body.replace("[AMOUNT]", str(rounded_amount))
    instance.request_body = body

    # Send request
    re = requests.post(f"{tx.requests_url}/tfemexico2", data=str(body),
                       headers={"Content-type": "application/text"})

    xml_api_res = re.content.decode('utf-8')
    req[TFEMXN_T] = body
    resp[TFEMXN_T] = xml_api_res
    instance.request_body = json.dumps(req)
    instance.response = json.dumps(resp)

    response = xmltodict.parse(xml_api_res)

    exceptionAppCode = find_key_in_nested_object(response, 'ns2:exceptionCode')
    exceptionAppMessage = find_key_in_nested_object(response, 'ns2:exceptionMessage')

    if re.status_code != 200 or exceptionAppCode or exceptionAppMessage:
        appCode = exceptionAppCode
        appMessage = exceptionAppMessage
        instance.vendor_response_code = appCode
        instance.vendor_response_msg = appMessage
        instance.status = "F"
        raise ValidationError({"code": appCode, "message": appMessage})

    instance.status = "S"
    return response


def sendRequestTfeMxnTopup2(instance):
    req = json.loads(instance.request_body)
    resp = json.loads(instance.response)
    ca = convert_currency("USD", "MXN", instance.ra)
    is_flag = False
    product = MovieStarProducts.objects.filter(skuId=instance.sid)
    if product.exists():
        product = product.first()
        is_flag = True
        ca = convert_currency("USD", "MXN", instance.vaam)
        ca['to']['amt'] = round(ca['to']['amt'])

    try:
        tx = TransactionAPI.objects.get(operator=TFEMXN_T)
        body = tx.body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({'operator': 'Operator does not exist'})

    body = body.replace("[execId]", str(instance.uid))
    body = body.replace("[MSISDN]", str(instance.msisdn))
    # crn_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    timestamp_suffix = timezone.now().strftime("%y%m%d%H%M%S")
    body = body.replace("[crntime]", timestamp_suffix)

    if "BCD" in instance.pid:
        rounded_amount = math.floor(ca["to"]["amt"])
    else:
        rounded_amount = math.ceil(ca["to"]["amt"])

    body = body.replace("[AMOUNT]", str(rounded_amount))
    instance.request_body = body

    # Send request
    re = requests.post(f"{tx.requests_url}/tfemexico2", data=str(body),
                       headers={"Content-type": "application/text"})

    xml_api_res = re.content.decode('utf-8')
    req[TFEMXN_T] = body
    resp[TFEMXN_T] = xml_api_res
    instance.request_body = json.dumps(req)
    instance.response = json.dumps(resp)

    response = xmltodict.parse(xml_api_res)

    exceptionAppCode = find_key_in_nested_object(response, 'ns2:exceptionCode')
    exceptionAppMessage = find_key_in_nested_object(response, 'ns2:exceptionMessage')

    if re.status_code != 200 or exceptionAppCode or exceptionAppMessage:
        appCode = exceptionAppCode
        appMessage = exceptionAppMessage
        instance.vendor_response_code = appCode
        instance.vendor_response_msg = appMessage
        instance.status = "F"
        raise ValidationError({"code": appCode, "message": appMessage})

    instance.status = "S"
    return response


def hashString(value: str):
    hash_object = hashlib.md5(value.encode("utf-8"))
    return hash_object


def sendRequestTfeMxnBolton(instance):
    req = json.loads(instance.request_body)
    resp = json.loads(instance.response)
    try:
        tx = TransactionAPI.objects.get(operator=TFEMXN_B)
        body = tx.body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({'operator': 'Operator doesnot exist'})
    uid_prefix = str(instance.uid).rsplit("-", 1)[0]
    timestamp_suffix = timezone.now().strftime("%y%m%d%H%M%S")  # 12-digit format

    final_uid = f"{uid_prefix}-{timestamp_suffix}"
    body = body.replace("[MessageID]", final_uid)
    body = body.replace("[MSISDN]", str(instance.msisdn))
    body = body.replace("[SKUID]", str(instance.sid))
    instance.request_body = body

    re = requests.post(f"{tx.requests_url}/tfemexico1", data=str(body),
                       headers={"Content-type": "application/text"})
    xml_api_res = re.content.decode('utf-8')
    req[TFEMXN_B] = body
    resp[TFEMXN_B] = xml_api_res
    instance.request_body = json.dumps(req)
    instance.response = json.dumps(resp)
    response = xmltodict.parse(xml_api_res)
    return response


# def consult_collection_tisi():
#     tx = TransactionAPI.objects.get(operator=TISI)
#     data = {
#         "codigo_distribuidor": "0000037"
#     }
#     re = requests.post(f"{tx.requests_url}/Servicio/ObtenerServicios", json=data, headers={
#         "Authorization": f"Bearer {tx.token}",
#         "Content-type": "application/json"
#     })
#     return json.loads(re.content.decode("utf-8"))
#
#
# def consult_debt_tisi(collection, instance):
#     try:
#         tx = TransactionAPI.objects.get(operator=TISI_DEBT)
#         data = tx.request_body
#     except TransactionAPI.DoesNotExist:
#         raise ValidationError({'operator': 'Operator doesnot exist'})
#     for collect in collection:
#         now = datetime.now()
#         data['id_servicio'] = collect.get("id_servicio")
#         data['numero_servicio'] = instance.msisdn
#         data['fecha_envio'] = str(now.strftime('%Y%m%d%H%M%S%f')[:19])
#         # body = body.replace("<CRN>", instance.pcrn)
#         # body = body.replace("<SKUID>", instance.sid)
#         instance.request_body = data
#         re = requests.post(
#             f"{tx.requests_url}/Servicio/ObtenerDeuda",
#             json=data,
#             headers={
#                 "Authorization": f"Bearer {tx.token}",
#                 "Content-type": "application/json",
#             },
#         )
#         res = json.loads(re.content.decode("utf-8"))
#         if not (isinstance(res, dict) and res.get("codigo")):
#             if res[0].get("monto_deuda"):
#                 response = res[0]
#                 response["service_id"] = collect.get("id_servicio")
#                 return response


def generate_reference_number():
    return str(uuid.uuid4().hex)[:16]


def sendRequestTisi(instance):
    is_flag = False
    product = MovieStarProducts.objects.filter(skuId=instance.sid)
    if product.exists():
        product = product.first()
        is_flag = True
        ca = convert_currency("USD", "PEN", instance.vaam)
        ca['to']['amt'] = round(ca['to']['amt'])
    try:
        tx = TransactionAPI.objects.get(operator=instance.opr)
        data = tx.request_body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({'operator': 'Operator doesnot exist'})
    now = datetime.now()
    data["numero"] = instance.msisdn
    data["fecha_envio"] = str(now.strftime('%Y%m%d%H%M%S%f')[:19])

    rounded_amount = math.floor(ca["to"]["amt"])

    data["importe"] = str(rounded_amount)
    # data["importe_pago"] = str(service_id.get("monto_deuda"))
    # data["id_servicio"] = str(service_id.get("service_id"))
    # data["numero_documento"] = str(service_id.get("numero_documento"))
    data["nro_transaccion_referencia"] = generate_reference_number()
    # body = body.replace("<CRN>", instance.pcrn)
    # body = body.replace("<SKUID>", instance.sid)
    instance.request_body = data
    token = external_login()
    if not token:
        raise ValidationError({'auth_error': 'Token not received from external login'})
    try:
        response = requests.post(
            f"{tx.requests_url}/Recarga/procesar",
            json=data,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-type": "application/json",
            },
            timeout=10  # optional but good practice
        )

        if response.status_code == 401:
            raise ValidationError({'auth': 'Access Token expired'})

        if response.status_code >= 400:
            raise ValidationError(
                {'error': f'Failed with status code {response.status_code}', 'response': response.text})

        return response.json()

    except requests.exceptions.RequestException as e:
        raise ValidationError({'request_error': f'Request failed: {str(e)}'})


def generate_alphanumeric_string(length):
    characters = string.digits
    return ''.join(random.choices(characters, k=length))


def sendLatamPayservice(instance):
    a = generate_alphanumeric_string(random.randint(1, 32))
    try:
        tx = TransactionAPI.objects.get(operator=LATAM_PAYSERVICE)
        body = tx.body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({"operator": "Operator doesnot exist"})
    body = body.replace("<nonceStr>", str(a))
    body = body.replace("<MSISDN>", instance.msisdn)
    body = body.replace("<AMOUNT>", str(float(instance.amt)))
    data = json.loads(body)
    data.pop("sign", None)
    std = "&".join([f"{key}={value}" for key, value in data.items()])

    result = hashlib.md5(std.encode("UTF-8")).hexdigest()
    body = body.replace("<sign>", result.upper())
    data = json.loads(body)
    data.pop("key", None)

    instance.request_body = data
    re = requests.post(
        f"{tx.requests_url}/serve/recharge/pay",
        json=data,
        headers={
            'Content-Type': 'application/json'
        },
    )
    return json.loads(re.content.decode("utf-8"))


def sendLatamPayin(instance):
    a = generate_alphanumeric_string(random.randint(1, 32))
    try:
        tx = TransactionAPI.objects.get(operator=LATAM_PAYIN)
        body = tx.body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({"operator": "Operator doesnot exist"})
    body = body.replace("<nonceStr>", str(a))
    body = body.replace("<MSISDN>", instance.msisdn)
    body = body.replace("<AMOUNT>", str(float(instance.amt)))
    data = json.loads(body)
    data.pop("sign", None)
    std = "&".join([f"{key}={value}" for key, value in data.items()])

    result = hashlib.md5(std.encode("UTF-8")).hexdigest()
    body = body.replace("<sign>", result.upper())
    data = json.loads(body)
    data.pop("key", None)

    instance.request_body = data
    re = requests.post(
        f"{tx.requests_url}/api/unified/collection/create",
        json=data,
        headers={
            'Content-Type': 'application/json'
        },
    )
    return json.loads(re.content.decode("utf-8"))


def sendLatamPayout(instance):
    a = generate_alphanumeric_string(random.randint(1, 32))
    try:
        tx = TransactionAPI.objects.get(operator=LATAM_PAYOUT)
        body = tx.body
    except TransactionAPI.DoesNotExist:
        raise ValidationError({"operator": "Operator doesnot exist"})
    body = body.replace("<nonceStr>", str(a))
    body = body.replace("<MSISDN>", instance.msisdn)
    body = body.replace("<AMOUNT>", str(float(instance.amt)))
    data = json.loads(body)
    data.pop("sign", None)
    std = "&".join([f"{key}={value}" for key, value in data.items()])

    result = hashlib.md5(std.encode("UTF-8")).hexdigest()
    body = body.replace("<sign>", result.upper())
    data = json.loads(body)
    data.pop("key", None)

    instance.request_body = data
    re = requests.post(
        f"{tx.requests_url}/serve/recharge/pay",
        json=data,
        headers={
            'Content-Type': 'application/json'
        },
    )
    return json.loads(re.content.decode("utf-8"))


def calculateAdminCommission(vendor: User, amount, product_type):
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
