from django.urls import path, include
from rest_framework.routers import DefaultRouter
from Authentication.views import DistributionLogin, VerifyToken
from Balance.views import WalletAPIView, ConvertCurrency
from MasterData.views import payin_webhook
from Products.views import GetProductApiView, GetProductByTypePostApiView, GenerateBarcodeApiView, PostProductApiView, \
    GetProductNoLoginView
from Transaction.views import TransactionDistributorView, GetTransactionStatusAPIView, TransactionWebhook, \
    QuerySubsAPIView, SimpleTransactionView, GetTransactionMxnStatusAPIView

router = DefaultRouter()
router.register('tn', TransactionDistributorView, basename='Distributor Transaction')
router.register('tnwh', TransactionWebhook, basename='Distributor Webhook Transaction')
router.register('wt', WalletAPIView, basename="Wallet")
router.register('querysubs', QuerySubsAPIView, basename="Query Subscriber")
router.register('tfemxn', SimpleTransactionView, basename="simple_transaction")

urlpatterns = [
    path("api/", include(router.urls)),
    path('api/dislogin', DistributionLogin.as_view(), name='Distribution login'),
    path('api/vrfjava', VerifyToken.as_view(), name="user for java"),
    path('api/gp', GetProductApiView.as_view(), name='Get Product'),
    path('api/gpv', PostProductApiView.as_view(), name='Get Product by vendor'),
    path('api/ger', ConvertCurrency.as_view(), name='GetExchangeRate'),
    path('api/gts', GetTransactionStatusAPIView.as_view(), name='Get Transaction Status View'),
    path('api/gts_mx', GetTransactionMxnStatusAPIView.as_view(), name='Get Transaction Mxn Status View'),
    path('api/get_product/', GetProductByTypePostApiView.as_view(), name='get-product-by-msisdn'),
    path('api/get_prod/', GetProductNoLoginView.as_view(), name='get-product-by-msisdn'),
    path("api/webhook", payin_webhook, name="simple_webhook"),
    path('api/generate-barcode/', GenerateBarcodeApiView.as_view(), name='generate-barcode')
]
