import hashlib
import json
import random
import string
import time

import requests
import xmltodict
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.response import Response

from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

from Balance.models import ExchangeRate
from DistributorAPI.helper import exchange_rate_date, find_key_in_nested_object
from Transaction.models import TransactionAPI
from .models import Product, AltanProduct, PC, ProductBarcode
from rest_framework.permissions import IsAuthenticated as AuthorisedProduct, IsAuthenticated, AllowAny
from .Serializer import GetProductSerializer, AltanProductSerializer
from Authentication.models import User
from rest_framework.filters import SearchFilter
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.generics import ListAPIView
from django_filters import rest_framework as filters


class ProductList(filters.FilterSet):
    vendor = filters.ModelChoiceFilter(
        field_name="vn__full_name", queryset=User.objects.all()
    )

    class Meta:
        model = Product
        fields = ["pdn", "vendor"]


class GetProductApiView(ListAPIView):
    queryset = Product.objects.all()
    serializer_class = GetProductSerializer
    permission_classes = [AuthorisedProduct]
    lookup_field = 'uid'
    filter_backends = [SearchFilter, DjangoFilterBackend]
    filterset_fields = ['vn__username']
    search_fields = ['vn__uid']
    http_method_names = ['get']

    def get_queryset(self):
        queryset = Product.objects.filter(is_deleted=False)

        if self.request.user.user_type == 2:
            queryset = queryset.filter(vn=self.request.user)
        elif self.request.user.user_type in [3, 4]:
            pc = PC.objects.filter(did=self.request.user).values_list('pid', flat=True)
            queryset = queryset.filter(id__in=pc)

        return queryset


class PostProductApiView(APIView):
    permission_classes = [AuthorisedProduct]

    def post(self, request, *args, **kwargs):
        vendor_username = request.data.get('vendor_username')

        if not vendor_username:
            return Response({"error": "Vendor username is required"}, status=400)

        if request.user.user_type == 2:
            vendor = get_object_or_404(User, username=vendor_username, user_type=2)
            products = Product.objects.filter(vn=vendor)

        elif request.user.user_type in [3, 4]:
            pc = PC.objects.filter(did=request.user).values_list('pid', flat=True)
            products = Product.objects.filter(id__in=pc, vn__username=vendor_username)

        else:
            return Response({"error": "Unauthorized user type"}, status=403)

        serializer = GetProductSerializer(products, many=True)
        return Response(serializer.data, status=200)


class AltanProductView(ModelViewSet):
    queryset = AltanProduct.objects.all()
    serializer_class = AltanProductSerializer
    permission_classes = [AuthorisedProduct]
    lookup_field = "uid"

    def create(self, request, *args, **kwargs):
        request.data["created_by"] = request.user.pk
        return super().create(request, *args, **kwargs)


class GetProductByTypePostApiView(APIView):
    permission_classes = [IsAuthenticated]
    OPERATOR_MVNO = "MVNO"
    OPERATOR_TELEFONICA = "TELEFONICA"
    OPERATOR_TFEMXN_Q = "TFEMXN_Q"
    CATEGORY_MVNO = "A"
    CATEGORY_NON_MVNO = "N"

    def post(self, request, *args, **kwargs):
        msisdn = request.data.get('msisdn')
        operator = request.data.get('opr')
        country = request.data.get('cuy')

        if not msisdn or not operator:
            return Response({"error": "Please provide 'msisdn' and 'opr'"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Step 1: Product type aur beId fetch karo with validation
            product_type, beId = self._get_product_info(msisdn, operator)

            # Step 2: Products filter karo
            queryset = self._filter_products(product_type, operator, request.user)
            serializer = GetProductSerializer(queryset, many=True)

            response_data = {
                "msisdn_info": {"beId": beId, "product": product_type},
                "products": serializer.data
            }
            return Response(response_data, status=status.HTTP_200_OK)

        except TransactionAPI.DoesNotExist:
            return Response({"error": "Operator not found"}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:  # Specific errors from validation
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"error": f"Server error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def _get_product_info(self, msisdn, operator):
        if operator == self.OPERATOR_MVNO:
            altan = TransactionAPI.objects.get(operator=self.OPERATOR_MVNO)
            response = requests.get(
                f"{altan.requests_url}/subscribers/msisdnInformation?msisdn={msisdn}",
                headers={"Authorization": f"Bearer {altan.token}", "Content-type": "application/json"},
                timeout=5
            )
            res = response.json()
            if response.status_code != 200:
                error_msg = "Unknown SubscriberId"
                raise ValueError(error_msg)  # MVNO ka specific error
            responseMsisdn = res["responseMsisdn"]
            return responseMsisdn["information"]["product"], responseMsisdn["information"]["beId"]

        elif operator == self.OPERATOR_TELEFONICA:
            instance = type('Instance', (), {'msisdn': msisdn, 'request_body': '', 'response': ''})()
            return self._validate_telefonica(instance), None  # TELEFONICA ka validation

        return operator, None  # Default case

    def _validate_telefonica(self, instance):
        req = {}
        resp = {}
        try:
            tx = TransactionAPI.objects.get(operator=self.OPERATOR_TFEMXN_Q)  # TELEFONICA maps to TFEMXN_Q
            body = tx.body.replace("[MSISDN]", str(instance.msisdn))
            re = requests.post(
                f"{tx.requests_url}/tfemexico",
                data=str(body),
                headers={"Content-type": "application/text"},
                timeout=5
            )
            xml_api_res = re.content.decode('utf-8')
            req[self.OPERATOR_TELEFONICA] = body
            resp[self.OPERATOR_TELEFONICA] = xml_api_res
            instance.request_body = json.dumps(req)
            instance.response = json.dumps(resp)

            res = xmltodict.parse(xml_api_res)
            substate = find_key_in_nested_object(res, 'v1:substate')
            exceptionAppCode = find_key_in_nested_object(res, 'ns2:exceptionAppCode')
            exceptionAppMessage = find_key_in_nested_object(res, 'ns2:exceptionAppMessage')
            exceptionAppCode2 = find_key_in_nested_object(res, 'ns3:exceptionAppCode')
            exceptionAppMessage2 = find_key_in_nested_object(res, 'ns3:exceptionAppMessage')

            if not substate:
                appCode = exceptionAppCode or exceptionAppCode2
                appMessage = exceptionAppMessage or exceptionAppMessage2
                error_msg = "Unknown SubscriberId"
                raise ValueError(error_msg)  # TELEFONICA ka specific error

            return self.OPERATOR_TELEFONICA  # Valid MSISDN, return operator as product_type

        except TransactionAPI.DoesNotExist:
            raise ValueError("TELEFONICA operator configuration not found")

    def _filter_products(self, product_type, operator, user):
        queryset = Product.objects.filter(product=product_type)
        if operator == self.OPERATOR_MVNO:
            queryset = queryset.filter(product_category=self.CATEGORY_MVNO)
        else:
            queryset = Product.objects.filter(product_category=self.CATEGORY_NON_MVNO)

        if user.user_type == 2:
            return queryset.filter(vn=user)
        elif user.user_type in [3, 4]:
            pc = PC.objects.filter(did=user).values_list('pid', flat=True)
            return queryset.filter(id__in=pc)
        return queryset


class GetProductNoLoginView(APIView):
    permission_classes = [AllowAny]

    OPERATOR_MVNO = "MVNO"
    OPERATOR_TELEFONICA = "TELEFONICA"
    OPERATOR_TFEMXN_Q = "TFEMXN_Q"
    CATEGORY_MVNO = "A"
    CATEGORY_NON_MVNO = "N"

    def post(self, request, *args, **kwargs):
        msisdn = request.data.get('msisdn')
        operator = request.data.get('opr')

        if not msisdn or not operator:
            return Response({"error": "Please provide 'msisdn' and 'opr'"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Step 1: Get product type and beId
            product_type, beId = self._get_product_info(msisdn, operator)

            # Step 2: Filter products based on product_type and operator
            queryset = self._filter_products(product_type, operator)
            serializer = GetProductSerializer(queryset, many=True)

            response_data = {
                "msisdn_info": {"beId": beId, "product": product_type},
                "products": serializer.data
            }
            return Response(response_data, status=status.HTTP_200_OK)

        except TransactionAPI.DoesNotExist:
            return Response({"error": "Operator not found"}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"error": f"Server error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def _get_product_info(self, msisdn, operator):
        if operator == self.OPERATOR_MVNO:
            altan = TransactionAPI.objects.get(operator=self.OPERATOR_MVNO)
            response = requests.get(
                f"{altan.requests_url}/subscribers/msisdnInformation?msisdn={msisdn}",
                headers={"Authorization": f"Bearer {altan.token}", "Content-type": "application/json"},
                timeout=5
            )
            res = response.json()
            if response.status_code != 200:
                raise ValueError("Unknown SubscriberId")
            responseMsisdn = res["responseMsisdn"]
            return responseMsisdn["information"]["product"], responseMsisdn["information"]["beId"]

        elif operator == self.OPERATOR_TELEFONICA:
            instance = type('Instance', (), {'msisdn': msisdn, 'request_body': '', 'response': ''})()
            return self._validate_telefonica(instance), None

        return operator, None

    def _validate_telefonica(self, instance):
        req, resp = {}, {}
        try:
            tx = TransactionAPI.objects.get(operator=self.OPERATOR_TFEMXN_Q)
            body = tx.body.replace("[MSISDN]", str(instance.msisdn))
            re = requests.post(
                f"{tx.requests_url}/tfemexico",
                data=str(body),
                headers={"Content-type": "application/text"},
                timeout=5
            )
            xml_api_res = re.content.decode('utf-8')
            req[self.OPERATOR_TELEFONICA] = body
            resp[self.OPERATOR_TELEFONICA] = xml_api_res
            instance.request_body = json.dumps(req)
            instance.response = json.dumps(resp)

            res = xmltodict.parse(xml_api_res)
            state = find_key_in_nested_object(res, 'v1:state')
            substate = find_key_in_nested_object(res, 'v1:substate')
            exceptionAppCode = find_key_in_nested_object(res, 'ns2:exceptionAppCode')
            exceptionAppMessage = find_key_in_nested_object(res, 'ns2:exceptionAppMessage')
            exceptionAppCode2 = find_key_in_nested_object(res, 'ns3:exceptionAppCode')
            exceptionAppMessage2 = find_key_in_nested_object(res, 'ns3:exceptionAppMessage')

            if not substate or state:
                raise ValueError("Unknown SubscriberId")

            return self.OPERATOR_TELEFONICA

        except TransactionAPI.DoesNotExist:
            raise ValueError("TELEFONICA operator configuration not found")

    def _filter_products(self, product_type, operator):
        if operator == self.OPERATOR_MVNO:
            return Product.objects.filter(product=product_type, product_category=self.CATEGORY_MVNO)
        else:
            return Product.objects.filter(product_category=self.CATEGORY_NON_MVNO)


class GenerateBarcodeApiView(APIView):
    permission_classes = [IsAuthenticated]

    def generate_alphanumeric_string(self, length):
        characters = string.digits
        return ''.join(random.choices(characters, k=length))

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

    def post(self, request, *args, **kwargs):
        skuid = request.data.get('Skuid', None)
        pdn = request.data.get('pdn', None)
        msisdn = request.data.get('msisdn', None)
        input_amt = request.data.get("amount", None)

        if not skuid:
            return Response({"error": "Please provide 'Skuid' in the request body"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            er = self.currency_conversion("USD", "MXN")
            # msisdn = ProductBarcode.objects.get(msisdn=msisdn)
            product = Product.objects.get(Skuid=skuid, pdn=pdn)
            product_crn = product.crn.prefix if product.crn else None
            # if product_crn == "USD":
            #     product_amount = (product.amt + product.bundle_fee) * er
            # else:
            #     product_amount = product.amt
            if product.pt == 2:  # Yeh tumhare topup type ka value hona chahiye
                if not input_amt:
                    return Response({"error": "Amount is required for topup"}, status=status.HTTP_400_BAD_REQUEST)
                try:
                    input_amount = float(input_amt)
                except ValueError:
                    return Response({"error": "Invalid amount format"}, status=status.HTTP_400_BAD_REQUEST)
                if input_amount < product.min_range or input_amount > product.max_range:
                    return Response({
                        "error": f"Amount must be between {product.min_range} and {product.max_range}"
                    }, status=status.HTTP_400_BAD_REQUEST)
                product_amount = input_amount * er if product_crn == "USD" else input_amount
            else:
                product_amount = (product.amt + product.bundle_fee) * er if product_crn == "USD" else product.amt
            adjusted_amount = product_amount * 100

            url = "https://pay.sipelatam.mx/api/unified/collection/create"
            nonce_str = self.generate_alphanumeric_string(random.randint(1, 32))
            mch_order_no = f"test_{int(time.time() * 1000)}"

            data = {
                "amount": str(int(adjusted_amount)),
                "appId": "00152762635",
                "currency": "MXN",
                "mchId": "880225000000152",
                "mchOrderNo": mch_order_no,
                "nonceStr": nonce_str,
                "notifyUrl": "https://buprolat.mitopup.com/api/webhook",
                "payType": "3",
                "key": "a4c9f2e317b68d1c5f0e93ab71c6d842"
            }

            std = "&".join([f"{key}={value}" for key, value in data.items()])
            sign = hashlib.md5(std.encode("UTF-8")).hexdigest().upper()

            payload = json.dumps({
                "appId": data["appId"],
                "mchId": data["mchId"],
                "mchOrderNo": data["mchOrderNo"],
                "nonceStr": data["nonceStr"],
                "notifyUrl": data["notifyUrl"],
                "payType": data["payType"],
                "amount": data["amount"],
                "currency": data["currency"],
                "sign": sign
            })

            tmid = request.data.get("tmid", None)
            if not tmid:
                return Response({"error": "Please provide 'tmid' in the request body"},
                                status=status.HTTP_400_BAD_REQUEST)

            headers = {
                'Content-Type': 'application/json',
                'tmid': tmid
            }

            payment_response = requests.post(url, headers=headers, data=payload)
            payment_data = payment_response.json()

            # Step 1: ProductBarcode model mein data save karo
            barcode_url = payment_data.get("url", None)
            order_id = payment_data.get("orderId", None)
            reference = payment_data.get("reference", None)
            product_barcode = ProductBarcode.objects.create(
                user=request.user,
                msisdn=msisdn,
                product=product,
                skuid=skuid,
                amount=product_amount,
                adjusted_amount=adjusted_amount,
                barcode_url=barcode_url,
                mch_order_no=mch_order_no,
                order_id=order_id,
                reference=reference,
                pt=product.pt,
                request_body=json.loads(payload),
                response_body=payment_response.json(),
                created_at=timezone.now()
            )

            # Step 2: Response banao
            return Response({
                "selected_product": {
                    "Skuid": product.Skuid,
                    "amt": product_amount,
                    "pdn": product.pdn
                },
                "payment_response": payment_data,

            }, status=status.HTTP_200_OK)

        except Product.DoesNotExist:
            return Response({"error": f"Product with Skuid '{skuid}' not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def external_login():
    url = "http://191.98.191.51:5050/Auth/token"
    payload = {
        "userName": "LA1115",
        "password": "OOXO=?SzC4pR"
    }

    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()  # raises error for 4xx/5xx
        return response.json().get("token")
    except requests.exceptions.RequestException as e:
        raise ValidationError({'auth_error': f'Login failed: {str(e)}'})
