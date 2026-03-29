import random
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils.translation import gettext_lazy as _
import uuid
from django.utils import timezone
from django.contrib.auth.validators import UnicodeUsernameValidator
from DistributorAPI.helper import createAPI
from MasterData.models import Currency
from Balance.models import Wallet, WalletCurrency


def setExpiryDateTimeForOTP():
    return timezone.now() + timezone.timedelta(minutes=10)


class CustomUserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, username, password=None, **extra_fields):

        if username is None:
            raise TypeError('Users must have an username.')

        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, username, password, **kwargs):

        if password is None:
            raise TypeError('Superusers must have a password.')

        user = self.create_user(username, password, **kwargs)
        user.is_superuser = True
        user.is_active = True
        user.is_staff = True
        user.user_type = 1
        user.crn = Currency.objects.filter(prefix="USD").last()
        user.save()
        print(user)
        commission = Wallet.objects.create(user_id=user, wallet_id=user.user_uid, created_by=user,
                                           wallet_name='COMMISSION')
        fxmargin = Wallet.objects.create(user_id=user, wallet_id=user.user_uid, created_by=user,
                                         wallet_name='FX_MARGIN')
        txmargin = Wallet.objects.create(user_id=user, wallet_id=user.user_uid, created_by=user,
                                         wallet_name='TX_MARGIN')
        WalletCurrency.objects.create(wallet_id=commission, currency='USD', amount=0, created_by=user)
        WalletCurrency.objects.create(wallet_id=fxmargin, currency='USD', amount=0, created_by=user)
        WalletCurrency.objects.create(wallet_id=txmargin, currency='USD', amount=0, created_by=user)
        return user


USER_TYPE = (
    (1, 'Admin'),
    (2, 'Vendor'),
    (3, 'Distributor'),
    (4, 'Sub Distributor'),
)


class User(AbstractBaseUser, PermissionsMixin):
    username_validator = UnicodeUsernameValidator()
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    logo = models.FileField(
        verbose_name="Profile",
        upload_to="profile",
        blank=True,
        null=True
    )
    username = models.CharField(
        _("username"),
        max_length=150,
        unique=True,
        help_text=_(
            "Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only."
        ),
        validators=[username_validator],
        error_messages={
            "unique": _("A user with that username already exists."),
        },
    )
    first_name = models.CharField(verbose_name=_("First Name"), max_length=20, blank=True, null=True)
    last_name = models.CharField(verbose_name=_("Last Name"), max_length=20, blank=True, null=True)
    email = models.EmailField(verbose_name=_("Email"), unique=True)
    country_code = models.CharField(max_length=4, verbose_name=_("Country Code"), blank=True)
    mobile = models.CharField(verbose_name=_("Mobile Number"), max_length=13)
    user_type = models.IntegerField(verbose_name=_("User Type"), blank=True, null=True, choices=USER_TYPE)
    parent_vendor = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name="child_vendors"
    )
    tca = models.FloatField(verbose_name=_("Topup Commission Amount"), blank=True, null=True)
    cp = models.CharField(verbose_name=_("Company Name"), blank=True, null=True)
    pca = models.FloatField(verbose_name=_("Plan Commission Amount"), blank=True, null=True)
    soca = models.FloatField(verbose_name=_("Special Offer Commission Plan"), blank=True, null=True)
    soct = models.FloatField(verbose_name=_("Special Offer Commission Topup"), blank=True, null=True)
    crn = models.ForeignKey('MasterData.Currency', verbose_name=_("Currency"), on_delete=models.SET_NULL, null=True,
                            blank=True, related_name='currency')
    dcrn = models.ManyToManyField('MasterData.Currency', verbose_name=_("Dist Currency"), blank=True)
    dwip = models.GenericIPAddressField(verbose_name=_("Development Whitelist IP"), blank=True, null=True)
    pwip = models.GenericIPAddressField(verbose_name=_("Production Whitelist IP"), blank=True, null=True)
    sdwip = models.GenericIPAddressField(verbose_name=_("Secondary Development Whitelist IP"), blank=True, null=True)
    spwip = models.GenericIPAddressField(verbose_name=_("Secondary Production Whitelist IP"), blank=True, null=True)
    user_uid = models.CharField(verbose_name=_("User uid"), null=True, blank=True)
    dist_api = models.CharField(verbose_name=_("Distributor api"), blank=True, null=True)
    vendor = models.ForeignKey('self', verbose_name=_("Vendor"), on_delete=models.SET_NULL, null=True,
                               blank=True, related_name="vendor_name")
    created_by = models.ForeignKey('self', verbose_name=_("Created By"), on_delete=models.SET_NULL, null=True,
                                   blank=True, related_name="created_by_name")
    phone_otp = models.IntegerField(blank=True, null=True)
    expiryDate = models.DateTimeField(default=setExpiryDateTimeForOTP)
    anb = models.BooleanField(default=False, verbose_name="Assign Negative Balance")
    # negative_balance_limit = models.IntegerField(
    #     verbose_name=_("Negative Balance Limit"),
    #     blank=True,
    #     null=True,
    #     help_text=_("Maximum allowed negative balance (in absolute value)."),
    # )
    is_active = models.BooleanField(default=True)
    is_block = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    date_joined = models.DateTimeField(verbose_name='Date Joined', default=timezone.now)
    daily_limit = models.IntegerField(verbose_name=_("Daily Limit"), blank=True, null=True)
    weekly_limit = models.IntegerField(verbose_name=_("Weekly limit"), blank=True, null=True)
    monthly_limit = models.IntegerField(verbose_name=_("Monthly limit"), blank=True, null=True)
    objects = CustomUserManager()
    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email', 'first_name', 'last_name', 'mobile']
    EMAIL_FIELD = 'email'
    otp_secret_key = models.CharField(max_length=64, null=True, blank=True)
    is_2fa = models.BooleanField(default=False)
    is_2fa_activated = models.BooleanField(default=False)
    is_mxn_wallet = models.BooleanField(default=False)
    total_trans_amt = models.FloatField(verbose_name='Total Transaction Amount', default=0)
    latest_access_token = models.TextField(verbose_name="Latest Access Token", blank=True, null=True)
    latest_refresh_token = models.TextField(verbose_name="Latest Refresh Token", blank=True, null=True)

    class Meta:
        swappable = 'AUTH_USER_MODEL'
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    def role(self):
        for i in USER_TYPE:
            if i[0] == self.user_type:
                return i[1].lower()


class AssignWalletCurrency(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="assign_credit")
    currency = models.CharField(max_length=3)
    amount = models.IntegerField(default=0)
    created_by = models.ForeignKey('self', verbose_name=_("Created By"), on_delete=models.SET_NULL, null=True,
                                   blank=True, related_name="created_by_name")
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user} - {self.currency}"


@receiver(pre_save, sender=User)
def generate_mid(sender, instance, **kwargs):
    if not instance.user_uid:
        model = instance.__class__
        flag = True
        while flag:
            unique_number = random.randint(10000000, 99999999)
            exist = model.objects.filter(user_uid=unique_number).exists()
            if not exist:
                instance.user_uid = unique_number
                instance.dist_api = createAPI(instance.username, unique_number)
                flag = False
