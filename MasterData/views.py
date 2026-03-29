import datetime
import json
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory, APIClient
from django.http import JsonResponse, HttpRequest
from django.views.decorators.csrf import csrf_exempt
from rest_framework.viewsets import ModelViewSet

from Balance.models import ExchangeRate
from DistributorAPI.helper import exchange_rate_date
from Products.models import ProductBarcode
from .Serializer import *
from .models import Currency, WebhookLog
from DistributorAPI.JwtAuthentication import IsAuthenticated
from rest_framework.exceptions import ValidationError


class CurrencyAPIView(ModelViewSet):
    queryset = Currency.objects.all()
    serializer_class = CurrencySerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "uid"

    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super().create(request, *args, **kwargs)


class CheckLimitView(ModelViewSet):
    queryset = CheckLimit.objects.all()
    serializer_class = CheckLimitSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "uid"


@csrf_exempt
def payin_webhook(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            mch_order_no = data.get('mchOrderNo')

            # Check if this mchOrderNo already exists
            if WebhookLog.objects.filter(mchOrderNo=mch_order_no).exists():
                return JsonResponse({'message': 'This Barcode has already been processed.'},
                                    status=400)

            successTime = data.get('successTime')
            converted_time = None
            if successTime:
                try:
                    if isinstance(successTime, (int, float)):
                        converted_time = datetime.datetime.fromtimestamp(successTime / 1000.0)
                    elif isinstance(successTime, str):
                        converted_time = datetime.datetime.fromisoformat(successTime)
                except (ValueError, OSError) as e:
                    print(f"Error parsing successTime: {e}")
                    converted_time = None

            # Create the webhook log
            webhook_log = WebhookLog.objects.create(
                mchId=data.get('mchId'),
                appId=data.get('appId'),
                orderId=data.get('orderId'),
                mchOrderNo=mch_order_no,
                channelOrderNo=data.get('channelOrderNo'),
                amount=data.get('amount', 0),
                fee=data.get('fee', 0),
                income=data.get('income', 0),
                status=data.get('status'),
                successTime=converted_time,
                reference=data.get('reference'),
                identifier=data.get('identifier'),
                nonceStr=data.get('nonceStr'),
                sign=data.get('sign'),
            )

            # Process transaction if status is 2
            if data.get('status') == 2:
                try:
                    product_barcode = ProductBarcode.objects.get(mch_order_no=mch_order_no)

                    # Trigger transaction and capture the response
                    transaction_response = trigger_transaction(product_barcode, webhook_log, request)

                    return JsonResponse({
                        "Webhook": "SUCCESS",
                        "Transaction Response": transaction_response
                    })

                except ProductBarcode.DoesNotExist:
                    return JsonResponse({'error': 'No matching ProductBarcode found'}, status=400)

            return JsonResponse({"WEBHOOK": "FAILURE"}, status=400)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)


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


def trigger_transaction(product_barcode, webhook_log, request):
    product = product_barcode.product
    operator = "MVNO" if product.product_category == "A" else "TELEFONICA"
    service = product.pt

    if operator == "MVNO":
        currency = "USD"
    elif operator == "TELEFONICA" and product.pt == 1:
        currency = "USD"
    else:
        currency = product.crn.prefix if product.crn else "USD"

    amount = 0 if service == 1 else product_barcode.amount
    er = currency_conversion("USD", "MXN")
    if product.crn.prefix == "USD" and product.pt == 2:
        amount = round(product_barcode.amount / er, 3)
    else:
        pass

    transaction_data = {
        "targetMSISDN": product_barcode.msisdn,
        "operator": operator,
        "country": "Mexico",
        "currency": currency,
        "Amount": amount,
        "productId": product.pdn,
        "skuID": product.Skuid,
        "service": service
    }

    # Use APIClient instead of APIRequestFactory
    client = APIClient()
    client.force_authenticate(user=product_barcode.user)

    response = client.post(
        '/api/tnwh/',
        data=transaction_data,
        format='json'
    )

    print(f"Transaction Response: {response.data}")
    return response.data
