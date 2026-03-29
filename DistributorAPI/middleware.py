# import json
# import logging
# from django.http import JsonResponse
# import traceback
# from django.utils import timezone
#
#
# logger = logging.getLogger("transaction")
#
#
# class ErrorMiddleware:
#     def __init__(self, get_response):
#         self.get_response = get_response
#
#     def __call__(self, request):
#         logger.info("Error middleware: call")
#         if "api/tn" in request.path and request.method == "POST":
#             data = json.loads(request.body)
#             service = data["service"]
#             amount = data["Amount"]
#             currency = data["currency"]
#             productId = data["productId"]
#             context = {'Amount': amount, 'productId': productId, 'currency': currency, 'service': service, 'trans_id': None,
#                        'status': 'FAIL', 'ven_transid': None, 'response_code': "192", 'response_message': "Vendor server busy. Please retry",
#                        'vendor_response_msg': 'Internal error', 'vendor_response_code': '1058800000',
#                        'dist_transid': None}
#         else:
#             context = {
#                 'response_code': "192",
#                 'response_message': "Vendor server busy. Please retry",
#                 'vendor_response_msg': 'Internal error',
#                 'vendor_response_code': '1058800000'
#             }
#
#         try:
#             response = self.get_response(request)
#         except Exception as e:
#             logger.error(response)
#             return JsonResponse(context, status=500)
#
#         if response.status_code == 500:
#             logger.error(response)
#             return JsonResponse(context, status=500)
#         logger.info("Error middleware: end")
#
#         return response
