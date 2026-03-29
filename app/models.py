from typing import Any, List, Optional

from sqlalchemy import BigInteger, Boolean, CheckConstraint, Date, DateTime, Double, ForeignKeyConstraint, Identity, Index, Integer, LargeBinary, Numeric, PrimaryKeyConstraint, SmallInteger, String, Text, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
import datetime
import decimal
import uuid


class Base(DeclarativeBase):
    pass


class AuthenticationPermissionpattern(Base):
    __tablename__ = 'Authentication_permissionpattern'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='Authentication_permissionpattern_pkey'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    module: Mapped[str] = mapped_column(String(30))
    method: Mapped[str] = mapped_column(String(30))

    Authentication_user_permission: Mapped[List['AuthenticationUserPermission']] = relationship('AuthenticationUserPermission', back_populates='permissionpattern')


class AuthenticationUser(Base):
    __tablename__ = 'Authentication_user'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Authentication_user_created_by_id_26ad448b_fk_Authentic'),
        ForeignKeyConstraint(['crn_id'], ['MasterData_currency.id'], deferrable=True, initially='DEFERRED', name='Authentication_user_crn_id_b57edebb_fk_MasterData_currency_id'),
        ForeignKeyConstraint(['parent_vendor_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Authentication_user_parent_vendor_id_ec23ea0e_fk_Authentic'),
        ForeignKeyConstraint(['vendor_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Authentication_user_vendor_id_8ee23b30_fk_Authentic'),
        ForeignKeyConstraint(['vn_local_crn_id'], ['MasterData_currency.id'], deferrable=True, initially='DEFERRED', name='Authentication_user_vn_local_crn_id_64f1b869_fk_MasterDat'),
        PrimaryKeyConstraint('id', name='Authentication_user_pkey'),
        UniqueConstraint('email', name='Authentication_user_email_key'),
        UniqueConstraint('uid', name='Authentication_user_uid_key'),
        UniqueConstraint('username', name='Authentication_user_username_key'),
        Index('Authentication_user_created_by_id_26ad448b', 'created_by_id'),
        Index('Authentication_user_crn_id_b57edebb', 'crn_id'),
        Index('Authentication_user_email_3ac14160_like', 'email'),
        Index('Authentication_user_parent_vendor_id_ec23ea0e', 'parent_vendor_id'),
        Index('Authentication_user_username_ab090f08_like', 'username'),
        Index('Authentication_user_vendor_id_8ee23b30', 'vendor_id'),
        Index('Authentication_user_vn_local_crn_id_64f1b869', 'vn_local_crn_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    password: Mapped[str] = mapped_column(String(128))
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    username: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(254))
    country_code: Mapped[str] = mapped_column(String(4))
    mobile: Mapped[str] = mapped_column(String(13))
    expiryDate: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    anb: Mapped[bool] = mapped_column(Boolean)
    is_active: Mapped[bool] = mapped_column(Boolean)
    is_block: Mapped[bool] = mapped_column(Boolean)
    is_staff: Mapped[bool] = mapped_column(Boolean)
    is_superuser: Mapped[bool] = mapped_column(Boolean)
    date_joined: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    is_2fa: Mapped[bool] = mapped_column(Boolean)
    is_2fa_activated: Mapped[bool] = mapped_column(Boolean)
    total_trans_amt: Mapped[float] = mapped_column(Double(53))
    is_mxn_wallet: Mapped[bool] = mapped_column(Boolean)
    last_login: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    logo: Mapped[Optional[str]] = mapped_column(String(100))
    first_name: Mapped[Optional[str]] = mapped_column(String(20))
    last_name: Mapped[Optional[str]] = mapped_column(String(20))
    user_type: Mapped[Optional[int]] = mapped_column(Integer)
    tca: Mapped[Optional[float]] = mapped_column(Double(53))
    cp: Mapped[Optional[str]] = mapped_column(String)
    pca: Mapped[Optional[float]] = mapped_column(Double(53))
    soca: Mapped[Optional[float]] = mapped_column(Double(53))
    soct: Mapped[Optional[float]] = mapped_column(Double(53))
    dwip: Mapped[Optional[Any]] = mapped_column(INET)
    pwip: Mapped[Optional[Any]] = mapped_column(INET)
    sdwip: Mapped[Optional[Any]] = mapped_column(INET)
    spwip: Mapped[Optional[Any]] = mapped_column(INET)
    user_uid: Mapped[Optional[str]] = mapped_column(String)
    dist_api: Mapped[Optional[str]] = mapped_column(String)
    phone_otp: Mapped[Optional[int]] = mapped_column(Integer)
    daily_limit: Mapped[Optional[int]] = mapped_column(Integer)
    weekly_limit: Mapped[Optional[int]] = mapped_column(Integer)
    monthly_limit: Mapped[Optional[int]] = mapped_column(Integer)
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    crn_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    vendor_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    vn_local_crn_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    otp_secret_key: Mapped[Optional[str]] = mapped_column(String(64))
    parent_vendor_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    negative_balance_limit: Mapped[Optional[int]] = mapped_column(Integer)
    latest_access_token: Mapped[Optional[str]] = mapped_column(Text)
    latest_refresh_token: Mapped[Optional[str]] = mapped_column(Text)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', remote_side=[id], foreign_keys=[created_by_id], back_populates='created_by_reverse')
    created_by_reverse: Mapped[List['AuthenticationUser']] = relationship('AuthenticationUser', remote_side=[created_by_id], foreign_keys=[created_by_id], back_populates='created_by')
    crn: Mapped[Optional['MasterDataCurrency']] = relationship('MasterDataCurrency', foreign_keys=[crn_id], back_populates='Authentication_user')
    parent_vendor: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', remote_side=[id], foreign_keys=[parent_vendor_id], back_populates='parent_vendor_reverse')
    parent_vendor_reverse: Mapped[List['AuthenticationUser']] = relationship('AuthenticationUser', remote_side=[parent_vendor_id], foreign_keys=[parent_vendor_id], back_populates='parent_vendor')
    vendor: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', remote_side=[id], foreign_keys=[vendor_id], back_populates='vendor_reverse')
    vendor_reverse: Mapped[List['AuthenticationUser']] = relationship('AuthenticationUser', remote_side=[vendor_id], foreign_keys=[vendor_id], back_populates='vendor')
    vn_local_crn: Mapped[Optional['MasterDataCurrency']] = relationship('MasterDataCurrency', foreign_keys=[vn_local_crn_id], back_populates='Authentication_user_')
    MasterData_currency: Mapped[List['MasterDataCurrency']] = relationship('MasterDataCurrency', foreign_keys='[MasterDataCurrency.created_by_id]', back_populates='created_by')
    Authentication_assignwalletcurrency: Mapped[List['AuthenticationAssignwalletcurrency']] = relationship('AuthenticationAssignwalletcurrency', back_populates='user')
    Authentication_commission: Mapped[List['AuthenticationCommission']] = relationship('AuthenticationCommission', back_populates='user')
    Authentication_distemail: Mapped[List['AuthenticationDistemail']] = relationship('AuthenticationDistemail', back_populates='distributor')
    Authentication_user_dcrn: Mapped[List['AuthenticationUserDcrn']] = relationship('AuthenticationUserDcrn', back_populates='user')
    Authentication_user_groups: Mapped[List['AuthenticationUserGroups']] = relationship('AuthenticationUserGroups', back_populates='user')
    Authentication_user_permission: Mapped[List['AuthenticationUserPermission']] = relationship('AuthenticationUserPermission', back_populates='user')
    Balance_balance: Mapped[List['BalanceBalance']] = relationship('BalanceBalance', foreign_keys='[BalanceBalance.created_by_id]', back_populates='created_by')
    Balance_balance_: Mapped[List['BalanceBalance']] = relationship('BalanceBalance', foreign_keys='[BalanceBalance.name_id]', back_populates='name')
    Balance_bundlefee: Mapped[List['BalanceBundlefee']] = relationship('BalanceBundlefee', back_populates='created_by')
    Balance_exchangerate: Mapped[List['BalanceExchangerate']] = relationship('BalanceExchangerate', back_populates='created_by')
    Balance_khatabook: Mapped[List['BalanceKhatabook']] = relationship('BalanceKhatabook', foreign_keys='[BalanceKhatabook.created_by_id]', back_populates='created_by')
    Balance_khatabook_: Mapped[List['BalanceKhatabook']] = relationship('BalanceKhatabook', foreign_keys='[BalanceKhatabook.distributor_id]', back_populates='distributor')
    Balance_reason: Mapped[List['BalanceReason']] = relationship('BalanceReason', back_populates='created_by')
    Balance_wallet: Mapped[List['BalanceWallet']] = relationship('BalanceWallet', foreign_keys='[BalanceWallet.created_by_id]', back_populates='created_by')
    Balance_wallet_: Mapped[List['BalanceWallet']] = relationship('BalanceWallet', foreign_keys='[BalanceWallet.user_id_id]', back_populates='user_id')
    MasterData_checklimit: Mapped[List['MasterDataChecklimit']] = relationship('MasterDataChecklimit', foreign_keys='[MasterDataChecklimit.created_by_id]', back_populates='created_by')
    MasterData_checklimit_: Mapped[List['MasterDataChecklimit']] = relationship('MasterDataChecklimit', foreign_keys='[MasterDataChecklimit.distributor_id]', back_populates='distributor')
    MasterData_lastidstore: Mapped[List['MasterDataLastidstore']] = relationship('MasterDataLastidstore', back_populates='created_by')
    MasterData_tfesverrorcodes: Mapped[List['MasterDataTfesverrorcodes']] = relationship('MasterDataTfesverrorcodes', back_populates='created_by')
    Products_altanproduct: Mapped[List['ProductsAltanproduct']] = relationship('ProductsAltanproduct', back_populates='created_by')
    Products_product: Mapped[List['ProductsProduct']] = relationship('ProductsProduct', foreign_keys='[ProductsProduct.created_by_id]', back_populates='created_by')
    Products_product_: Mapped[List['ProductsProduct']] = relationship('ProductsProduct', foreign_keys='[ProductsProduct.vn_id]', back_populates='vn')
    Transaction_blockederrorresponse: Mapped[List['TransactionBlockederrorresponse']] = relationship('TransactionBlockederrorresponse', back_populates='created_by')
    Transaction_reportdownloadhistory: Mapped[List['TransactionReportdownloadhistory']] = relationship('TransactionReportdownloadhistory', back_populates='user')
    Transaction_transaction: Mapped[List['TransactionTransaction']] = relationship('TransactionTransaction', foreign_keys='[TransactionTransaction.created_by_id]', back_populates='created_by')
    Transaction_transaction_: Mapped[List['TransactionTransaction']] = relationship('TransactionTransaction', foreign_keys='[TransactionTransaction.distributor_id]', back_populates='distributor')
    Transaction_transaction1: Mapped[List['TransactionTransaction']] = relationship('TransactionTransaction', foreign_keys='[TransactionTransaction.super_vendor_id]', back_populates='super_vendor')
    Transaction_transaction2: Mapped[List['TransactionTransaction']] = relationship('TransactionTransaction', foreign_keys='[TransactionTransaction.vendor_id]', back_populates='vendor')
    Transaction_transactionapi: Mapped[List['TransactionTransactionapi']] = relationship('TransactionTransactionapi', back_populates='created_by')
    Transaction_transactionmxn: Mapped[List['TransactionTransactionmxn']] = relationship('TransactionTransactionmxn', foreign_keys='[TransactionTransactionmxn.created_by_id]', back_populates='created_by')
    Transaction_transactionmxn_: Mapped[List['TransactionTransactionmxn']] = relationship('TransactionTransactionmxn', foreign_keys='[TransactionTransactionmxn.distributor_id]', back_populates='distributor')
    Transaction_transactionmxn1: Mapped[List['TransactionTransactionmxn']] = relationship('TransactionTransactionmxn', foreign_keys='[TransactionTransactionmxn.super_vendor_id]', back_populates='super_vendor')
    Transaction_transactionmxn2: Mapped[List['TransactionTransactionmxn']] = relationship('TransactionTransactionmxn', foreign_keys='[TransactionTransactionmxn.vendor_id]', back_populates='vendor')
    Transaction_unknownsubscriber: Mapped[List['TransactionUnknownsubscriber']] = relationship('TransactionUnknownsubscriber', back_populates='created_by')
    Utils_blocknumber: Mapped[List['UtilsBlocknumber']] = relationship('UtilsBlocknumber', back_populates='created_by')
    access_token_log: Mapped[List['AccessTokenLog']] = relationship('AccessTokenLog', back_populates='user')
    django_admin_log: Mapped[List['DjangoAdminLog']] = relationship('DjangoAdminLog', back_populates='user')
    Authentication_user_user_permissions: Mapped[List['AuthenticationUserUserPermissions']] = relationship('AuthenticationUserUserPermissions', back_populates='user')
    Balance_walletcurrency: Mapped[List['BalanceWalletcurrency']] = relationship('BalanceWalletcurrency', back_populates='created_by')
    Products_pc: Mapped[List['ProductsPc']] = relationship('ProductsPc', foreign_keys='[ProductsPc.created_by_id]', back_populates='created_by')
    Products_pc_: Mapped[List['ProductsPc']] = relationship('ProductsPc', foreign_keys='[ProductsPc.did_id]', back_populates='did')
    Products_pc1: Mapped[List['ProductsPc']] = relationship('ProductsPc', foreign_keys='[ProductsPc.svid_id]', back_populates='svid')
    Products_pc2: Mapped[List['ProductsPc']] = relationship('ProductsPc', foreign_keys='[ProductsPc.vid_id]', back_populates='vid')
    Products_productbarcode: Mapped[List['ProductsProductbarcode']] = relationship('ProductsProductbarcode', back_populates='user')
    Products_topupdisplayamount: Mapped[List['ProductsTopupdisplayamount']] = relationship('ProductsTopupdisplayamount', back_populates='created_by')


class MasterDataCurrency(Base):
    __tablename__ = 'MasterData_currency'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='MasterData_currency_created_by_id_91d58c15_fk_Authentic'),
        PrimaryKeyConstraint('id', name='MasterData_currency_pkey'),
        Index('MasterData_currency_created_by_id_91d58c15', 'created_by_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    name: Mapped[str] = mapped_column(String(20))
    prefix: Mapped[str] = mapped_column(String(3))
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    Authentication_user: Mapped[List['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys='[AuthenticationUser.crn_id]', back_populates='crn')
    Authentication_user_: Mapped[List['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys='[AuthenticationUser.vn_local_crn_id]', back_populates='vn_local_crn')
    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[created_by_id], back_populates='MasterData_currency')
    Authentication_user_dcrn: Mapped[List['AuthenticationUserDcrn']] = relationship('AuthenticationUserDcrn', back_populates='currency')
    MasterData_moviestarproducts: Mapped[List['MasterDataMoviestarproducts']] = relationship('MasterDataMoviestarproducts', back_populates='currency')
    Products_product: Mapped[List['ProductsProduct']] = relationship('ProductsProduct', back_populates='crn')


class MasterDataEmailgateway(Base):
    __tablename__ = 'MasterData_emailgateway'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='MasterData_emailgateway_pkey'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    host: Mapped[Optional[str]] = mapped_column(String(100))
    port: Mapped[Optional[str]] = mapped_column(String(100))
    username: Mapped[Optional[str]] = mapped_column(Text)
    password: Mapped[Optional[str]] = mapped_column(Text)
    apiKey: Mapped[Optional[str]] = mapped_column(Text)
    senderEmail: Mapped[Optional[str]] = mapped_column(Text)
    gateway_type: Mapped[Optional[int]] = mapped_column(Integer)


class MasterDataPaymentgateway(Base):
    __tablename__ = 'MasterData_paymentgateway'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='MasterData_paymentgateway_pkey'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    gateway_type: Mapped[int] = mapped_column(Integer)
    publishable_key: Mapped[Optional[str]] = mapped_column(String(256))
    secret_key: Mapped[Optional[str]] = mapped_column(String(256))


class MasterDataSmsgateway(Base):
    __tablename__ = 'MasterData_smsgateway'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='MasterData_smsgateway_pkey'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    SID: Mapped[str] = mapped_column(Text)
    token: Mapped[str] = mapped_column(Text)
    MessageServiceID: Mapped[str] = mapped_column(Text)
    phone_no: Mapped[str] = mapped_column(String(20))
    gateway_type: Mapped[Optional[int]] = mapped_column(Integer)


class MasterDataWebhooklog(Base):
    __tablename__ = 'MasterData_webhooklog'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='MasterData_webhooklog_pkey'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    status: Mapped[int] = mapped_column(Integer)
    amount: Mapped[decimal.Decimal] = mapped_column(Numeric(10, 2))
    sign: Mapped[str] = mapped_column(String(255))
    fee: Mapped[decimal.Decimal] = mapped_column(Numeric(10, 2))
    income: Mapped[decimal.Decimal] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    mchId: Mapped[Optional[int]] = mapped_column(BigInteger)
    orderId: Mapped[Optional[str]] = mapped_column(String(255))
    mchOrderNo: Mapped[Optional[str]] = mapped_column(String(255))
    appId: Mapped[Optional[str]] = mapped_column(String(255))
    channelOrderNo: Mapped[Optional[str]] = mapped_column(String(255))
    identifier: Mapped[Optional[str]] = mapped_column(String(255))
    nonceStr: Mapped[Optional[str]] = mapped_column(String(255))
    reference: Mapped[Optional[str]] = mapped_column(String(255))
    successTime: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))


class AuthGroup(Base):
    __tablename__ = 'auth_group'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='auth_group_pkey'),
        UniqueConstraint('name', name='auth_group_name_key'),
        Index('auth_group_name_a6ea08ec_like', 'name')
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    name: Mapped[str] = mapped_column(String(150))

    Authentication_user_groups: Mapped[List['AuthenticationUserGroups']] = relationship('AuthenticationUserGroups', back_populates='group')
    auth_group_permissions: Mapped[List['AuthGroupPermissions']] = relationship('AuthGroupPermissions', back_populates='group')


class DjangoApschedulerDjangojob(Base):
    __tablename__ = 'django_apscheduler_djangojob'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='django_apscheduler_djangojob_pkey'),
        Index('django_apscheduler_djangojob_next_run_time_2f022619', 'next_run_time')
    )

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    job_state: Mapped[bytes] = mapped_column(LargeBinary)
    next_run_time: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))

    django_apscheduler_djangojobexecution: Mapped[List['DjangoApschedulerDjangojobexecution']] = relationship('DjangoApschedulerDjangojobexecution', back_populates='job')


class DjangoCeleryBeatClockedschedule(Base):
    __tablename__ = 'django_celery_beat_clockedschedule'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='django_celery_beat_clockedschedule_pkey'),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    clocked_time: Mapped[datetime.datetime] = mapped_column(DateTime(True))

    django_celery_beat_periodictask: Mapped[List['DjangoCeleryBeatPeriodictask']] = relationship('DjangoCeleryBeatPeriodictask', back_populates='clocked')


class DjangoCeleryBeatCrontabschedule(Base):
    __tablename__ = 'django_celery_beat_crontabschedule'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='django_celery_beat_crontabschedule_pkey'),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    minute: Mapped[str] = mapped_column(String(240))
    hour: Mapped[str] = mapped_column(String(96))
    day_of_week: Mapped[str] = mapped_column(String(64))
    day_of_month: Mapped[str] = mapped_column(String(124))
    month_of_year: Mapped[str] = mapped_column(String(64))
    timezone: Mapped[str] = mapped_column(String(63))

    django_celery_beat_periodictask: Mapped[List['DjangoCeleryBeatPeriodictask']] = relationship('DjangoCeleryBeatPeriodictask', back_populates='crontab')


class DjangoCeleryBeatIntervalschedule(Base):
    __tablename__ = 'django_celery_beat_intervalschedule'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='django_celery_beat_intervalschedule_pkey'),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    every: Mapped[int] = mapped_column(Integer)
    period: Mapped[str] = mapped_column(String(24))

    django_celery_beat_periodictask: Mapped[List['DjangoCeleryBeatPeriodictask']] = relationship('DjangoCeleryBeatPeriodictask', back_populates='interval')


class DjangoCeleryBeatPeriodictasks(Base):
    __tablename__ = 'django_celery_beat_periodictasks'
    __table_args__ = (
        PrimaryKeyConstraint('ident', name='django_celery_beat_periodictasks_pkey'),
    )

    ident: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    last_update: Mapped[datetime.datetime] = mapped_column(DateTime(True))


class DjangoCeleryBeatSolarschedule(Base):
    __tablename__ = 'django_celery_beat_solarschedule'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='django_celery_beat_solarschedule_pkey'),
        UniqueConstraint('event', 'latitude', 'longitude', name='django_celery_beat_solar_event_latitude_longitude_ba64999a_uniq')
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    event: Mapped[str] = mapped_column(String(24))
    latitude: Mapped[decimal.Decimal] = mapped_column(Numeric(9, 6))
    longitude: Mapped[decimal.Decimal] = mapped_column(Numeric(9, 6))

    django_celery_beat_periodictask: Mapped[List['DjangoCeleryBeatPeriodictask']] = relationship('DjangoCeleryBeatPeriodictask', back_populates='solar')


class DjangoCeleryResultsChordcounter(Base):
    __tablename__ = 'django_celery_results_chordcounter'
    __table_args__ = (
        CheckConstraint('count >= 0', name='django_celery_results_chordcounter_count_check'),
        PrimaryKeyConstraint('id', name='django_celery_results_chordcounter_pkey'),
        UniqueConstraint('group_id', name='django_celery_results_chordcounter_group_id_key'),
        Index('django_celery_results_chordcounter_group_id_1f70858c_like', 'group_id')
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    group_id: Mapped[str] = mapped_column(String(255))
    sub_tasks: Mapped[str] = mapped_column(Text)
    count: Mapped[int] = mapped_column(Integer)


class DjangoCeleryResultsGroupresult(Base):
    __tablename__ = 'django_celery_results_groupresult'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='django_celery_results_groupresult_pkey'),
        UniqueConstraint('group_id', name='django_celery_results_groupresult_group_id_key'),
        Index('django_cele_date_cr_bd6c1d_idx', 'date_created'),
        Index('django_cele_date_do_caae0e_idx', 'date_done'),
        Index('django_celery_results_groupresult_group_id_a085f1a9_like', 'group_id')
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    group_id: Mapped[str] = mapped_column(String(255))
    date_created: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    date_done: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    content_type: Mapped[str] = mapped_column(String(128))
    content_encoding: Mapped[str] = mapped_column(String(64))
    result: Mapped[Optional[str]] = mapped_column(Text)


class DjangoCeleryResultsTaskresult(Base):
    __tablename__ = 'django_celery_results_taskresult'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='django_celery_results_taskresult_pkey'),
        UniqueConstraint('task_id', name='django_celery_results_taskresult_task_id_key'),
        Index('django_cele_date_cr_f04a50_idx', 'date_created'),
        Index('django_cele_date_do_f59aad_idx', 'date_done'),
        Index('django_cele_status_9b6201_idx', 'status'),
        Index('django_cele_task_na_08aec9_idx', 'task_name'),
        Index('django_cele_worker_d54dd8_idx', 'worker'),
        Index('django_celery_results_taskresult_task_id_de0d95bf_like', 'task_id')
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    task_id: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(50))
    content_type: Mapped[str] = mapped_column(String(128))
    content_encoding: Mapped[str] = mapped_column(String(64))
    date_done: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    date_created: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    result: Mapped[Optional[str]] = mapped_column(Text)
    traceback: Mapped[Optional[str]] = mapped_column(Text)
    meta: Mapped[Optional[str]] = mapped_column(Text)
    task_args: Mapped[Optional[str]] = mapped_column(Text)
    task_kwargs: Mapped[Optional[str]] = mapped_column(Text)
    task_name: Mapped[Optional[str]] = mapped_column(String(255))
    worker: Mapped[Optional[str]] = mapped_column(String(100))
    periodic_task_name: Mapped[Optional[str]] = mapped_column(String(255))


class DjangoContentType(Base):
    __tablename__ = 'django_content_type'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='django_content_type_pkey'),
        UniqueConstraint('app_label', 'model', name='django_content_type_app_label_model_76bd3d3b_uniq')
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    app_label: Mapped[str] = mapped_column(String(100))
    model: Mapped[str] = mapped_column(String(100))

    auth_permission: Mapped[List['AuthPermission']] = relationship('AuthPermission', back_populates='content_type')
    django_admin_log: Mapped[List['DjangoAdminLog']] = relationship('DjangoAdminLog', back_populates='content_type')


class DjangoMigrations(Base):
    __tablename__ = 'django_migrations'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='django_migrations_pkey'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    app: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(255))
    applied: Mapped[datetime.datetime] = mapped_column(DateTime(True))


class DjangoSession(Base):
    __tablename__ = 'django_session'
    __table_args__ = (
        PrimaryKeyConstraint('session_key', name='django_session_pkey'),
        Index('django_session_expire_date_a5c62663', 'expire_date'),
        Index('django_session_session_key_c0390e0f_like', 'session_key')
    )

    session_key: Mapped[str] = mapped_column(String(40), primary_key=True)
    session_data: Mapped[str] = mapped_column(Text)
    expire_date: Mapped[datetime.datetime] = mapped_column(DateTime(True))


class DjangoSummernoteAttachment(Base):
    __tablename__ = 'django_summernote_attachment'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='django_summernote_attachment_pkey'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    file: Mapped[str] = mapped_column(String(100))
    uploaded: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    name: Mapped[Optional[str]] = mapped_column(String(255))


class SilkRequest(Base):
    __tablename__ = 'silk_request'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='silk_request_pkey'),
        Index('silk_request_id_5a356c4f_like', 'id'),
        Index('silk_request_path_9f3d798e', 'path'),
        Index('silk_request_path_9f3d798e_like', 'path'),
        Index('silk_request_start_time_1300bc58', 'start_time'),
        Index('silk_request_view_name_68559f7b', 'view_name'),
        Index('silk_request_view_name_68559f7b_like', 'view_name')
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    path: Mapped[str] = mapped_column(String(190))
    query_params: Mapped[str] = mapped_column(Text)
    raw_body: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    method: Mapped[str] = mapped_column(String(10))
    start_time: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    encoded_headers: Mapped[str] = mapped_column(Text)
    pyprofile: Mapped[str] = mapped_column(Text)
    num_sql_queries: Mapped[int] = mapped_column(Integer)
    prof_file: Mapped[str] = mapped_column(String(300))
    view_name: Mapped[Optional[str]] = mapped_column(String(190))
    end_time: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    time_taken: Mapped[Optional[float]] = mapped_column(Double(53))
    meta_time: Mapped[Optional[float]] = mapped_column(Double(53))
    meta_num_queries: Mapped[Optional[int]] = mapped_column(Integer)
    meta_time_spent_queries: Mapped[Optional[float]] = mapped_column(Double(53))

    silk_profile: Mapped[List['SilkProfile']] = relationship('SilkProfile', back_populates='request')
    silk_response: Mapped['SilkResponse'] = relationship('SilkResponse', uselist=False, back_populates='request')
    silk_sqlquery: Mapped[List['SilkSqlquery']] = relationship('SilkSqlquery', back_populates='request')


class AuthenticationAssignwalletcurrency(Base):
    __tablename__ = 'Authentication_assignwalletcurrency'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_assignwalletcurrency.id'], deferrable=True, initially='DEFERRED', name='Authentication_assig_created_by_id_f9d97d48_fk_Authentic'),
        ForeignKeyConstraint(['user_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Authentication_assig_user_id_1262448b_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Authentication_assignwalletcurrency_pkey'),
        UniqueConstraint('uid', name='Authentication_assignwalletcurrency_uid_key'),
        Index('Authentication_assignwalletcurrency_created_by_id_f9d97d48', 'created_by_id'),
        Index('Authentication_assignwalletcurrency_user_id_1262448b', 'user_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    currency: Mapped[str] = mapped_column(String(3))
    amount: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    user_id: Mapped[int] = mapped_column(BigInteger)
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationAssignwalletcurrency']] = relationship('AuthenticationAssignwalletcurrency', remote_side=[id], back_populates='created_by_reverse')
    created_by_reverse: Mapped[List['AuthenticationAssignwalletcurrency']] = relationship('AuthenticationAssignwalletcurrency', remote_side=[created_by_id], back_populates='created_by')
    user: Mapped['AuthenticationUser'] = relationship('AuthenticationUser', back_populates='Authentication_assignwalletcurrency')


class AuthenticationCommission(Base):
    __tablename__ = 'Authentication_commission'
    __table_args__ = (
        ForeignKeyConstraint(['user_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Authentication_commi_user_id_63f9c407_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Authentication_commission_pkey'),
        Index('Authentication_commission_user_id_63f9c407', 'user_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    is_slab: Mapped[bool] = mapped_column(Boolean)
    tcf: Mapped[Optional[int]] = mapped_column(Integer)
    tct: Mapped[Optional[int]] = mapped_column(Integer)
    tca: Mapped[Optional[int]] = mapped_column(Integer)
    stcf: Mapped[Optional[int]] = mapped_column(Integer)
    stct: Mapped[Optional[int]] = mapped_column(Integer)
    stca: Mapped[Optional[int]] = mapped_column(Integer)
    bcf: Mapped[Optional[int]] = mapped_column(Integer)
    bct: Mapped[Optional[int]] = mapped_column(Integer)
    bca: Mapped[Optional[int]] = mapped_column(Integer)
    sbcf: Mapped[Optional[int]] = mapped_column(Integer)
    sbct: Mapped[Optional[int]] = mapped_column(Integer)
    sbca: Mapped[Optional[int]] = mapped_column(Integer)
    user_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    user: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Authentication_commission')


class AuthenticationDistemail(Base):
    __tablename__ = 'Authentication_distemail'
    __table_args__ = (
        ForeignKeyConstraint(['distributor_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Authentication_diste_distributor_id_dd024f15_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Authentication_distemail_pkey'),
        Index('Authentication_distemail_distributor_id_dd024f15', 'distributor_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    email: Mapped[str] = mapped_column(String(254))
    distributor_id: Mapped[int] = mapped_column(BigInteger)

    distributor: Mapped['AuthenticationUser'] = relationship('AuthenticationUser', back_populates='Authentication_distemail')


class AuthenticationUserDcrn(Base):
    __tablename__ = 'Authentication_user_dcrn'
    __table_args__ = (
        ForeignKeyConstraint(['currency_id'], ['MasterData_currency.id'], deferrable=True, initially='DEFERRED', name='Authentication_user__currency_id_2cdd4263_fk_MasterDat'),
        ForeignKeyConstraint(['user_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Authentication_user__user_id_666cf3ea_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Authentication_user_dcrn_pkey'),
        UniqueConstraint('user_id', 'currency_id', name='Authentication_user_dcrn_user_id_currency_id_d6d74e60_uniq'),
        Index('Authentication_user_dcrn_currency_id_2cdd4263', 'currency_id'),
        Index('Authentication_user_dcrn_user_id_666cf3ea', 'user_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    currency_id: Mapped[int] = mapped_column(BigInteger)

    currency: Mapped['MasterDataCurrency'] = relationship('MasterDataCurrency', back_populates='Authentication_user_dcrn')
    user: Mapped['AuthenticationUser'] = relationship('AuthenticationUser', back_populates='Authentication_user_dcrn')


class AuthenticationUserGroups(Base):
    __tablename__ = 'Authentication_user_groups'
    __table_args__ = (
        ForeignKeyConstraint(['group_id'], ['auth_group.id'], deferrable=True, initially='DEFERRED', name='Authentication_user_groups_group_id_9e1163a5_fk_auth_group_id'),
        ForeignKeyConstraint(['user_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Authentication_user__user_id_56879edf_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Authentication_user_groups_pkey'),
        UniqueConstraint('user_id', 'group_id', name='Authentication_user_groups_user_id_group_id_7b0e1b22_uniq'),
        Index('Authentication_user_groups_group_id_9e1163a5', 'group_id'),
        Index('Authentication_user_groups_user_id_56879edf', 'user_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    group_id: Mapped[int] = mapped_column(Integer)

    group: Mapped['AuthGroup'] = relationship('AuthGroup', back_populates='Authentication_user_groups')
    user: Mapped['AuthenticationUser'] = relationship('AuthenticationUser', back_populates='Authentication_user_groups')


class AuthenticationUserPermission(Base):
    __tablename__ = 'Authentication_user_permission'
    __table_args__ = (
        ForeignKeyConstraint(['permissionpattern_id'], ['Authentication_permissionpattern.id'], deferrable=True, initially='DEFERRED', name='Authentication_user__permissionpattern_id_0b11fb69_fk_Authentic'),
        ForeignKeyConstraint(['user_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Authentication_user__user_id_0af181df_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Authentication_user_permission_pkey'),
        UniqueConstraint('user_id', 'permissionpattern_id', name='Authentication_user_perm_user_id_permissionpatter_ca7312e8_uniq'),
        Index('Authentication_user_permission_permissionpattern_id_0b11fb69', 'permissionpattern_id'),
        Index('Authentication_user_permission_user_id_0af181df', 'user_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    permissionpattern_id: Mapped[int] = mapped_column(BigInteger)

    permissionpattern: Mapped['AuthenticationPermissionpattern'] = relationship('AuthenticationPermissionpattern', back_populates='Authentication_user_permission')
    user: Mapped['AuthenticationUser'] = relationship('AuthenticationUser', back_populates='Authentication_user_permission')


class BalanceBalance(Base):
    __tablename__ = 'Balance_balance'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Balance_balance_created_by_id_8a75901f_fk_Authentic'),
        ForeignKeyConstraint(['name_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Balance_balance_name_id_81c89294_fk_Authentication_user_id'),
        PrimaryKeyConstraint('id', name='Balance_balance_pkey'),
        Index('Balance_balance_created_by_id_8a75901f', 'created_by_id'),
        Index('Balance_balance_name_id_81c89294', 'name_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    CN: Mapped[str] = mapped_column(String(3))
    TA: Mapped[float] = mapped_column(Double(53))
    transaction_id: Mapped[str] = mapped_column(String(100))
    Date_: Mapped[Optional[datetime.date]] = mapped_column('Date', Date)
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    name_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    reason: Mapped[Optional[str]] = mapped_column(String(255))
    remarks: Mapped[Optional[str]] = mapped_column(Text)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[created_by_id], back_populates='Balance_balance')
    name: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[name_id], back_populates='Balance_balance_')


class BalanceBundlefee(Base):
    __tablename__ = 'Balance_bundlefee'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Balance_bundlefee_created_by_id_e35d6a98_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Balance_bundlefee_pkey'),
        Index('Balance_bundlefee_created_by_id_e35d6a98', 'created_by_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    fee: Mapped[float] = mapped_column(Double(53))
    trans_id: Mapped[str] = mapped_column(String(50))
    product_crn: Mapped[str] = mapped_column(String(20))
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Balance_bundlefee')


class BalanceExchangerate(Base):
    __tablename__ = 'Balance_exchangerate'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Balance_exchangerate_created_by_id_c490a53a_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Balance_exchangerate_pkey'),
        Index('Balance_exchangerate_created_by_id_c490a53a', 'created_by_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    amt: Mapped[Optional[float]] = mapped_column(Double(53))
    fcn: Mapped[Optional[str]] = mapped_column(String(20))
    tcn: Mapped[Optional[str]] = mapped_column(String(20))
    tcr: Mapped[Optional[float]] = mapped_column(Double(53))
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Balance_exchangerate')


class BalanceKhatabook(Base):
    __tablename__ = 'Balance_khatabook'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Balance_khatabook_created_by_id_cab100ad_fk_Authentic'),
        ForeignKeyConstraint(['distributor_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Balance_khatabook_distributor_id_4d5f368a_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Balance_khatabook_pkey'),
        Index('Balance_khatabook_created_by_id_cab100ad', 'created_by_id'),
        Index('Balance_khatabook_distributor_id_4d5f368a', 'distributor_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    opening_balance: Mapped[float] = mapped_column(Double(53))
    closing_balance: Mapped[float] = mapped_column(Double(53))
    currency: Mapped[str] = mapped_column(String(3))
    distributor_id: Mapped[int] = mapped_column(BigInteger)
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[created_by_id], back_populates='Balance_khatabook')
    distributor: Mapped['AuthenticationUser'] = relationship('AuthenticationUser', foreign_keys=[distributor_id], back_populates='Balance_khatabook_')


class BalanceReason(Base):
    __tablename__ = 'Balance_reason'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Balance_reason_created_by_id_a8e35b16_fk_Authentication_user_id'),
        PrimaryKeyConstraint('id', name='Balance_reason_pkey'),
        Index('Balance_reason_created_by_id_a8e35b16', 'created_by_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    reason: Mapped[Optional[str]] = mapped_column(String(255))
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Balance_reason')


class BalanceWallet(Base):
    __tablename__ = 'Balance_wallet'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Balance_wallet_created_by_id_f05bee2f_fk_Authentication_user_id'),
        ForeignKeyConstraint(['user_id_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Balance_wallet_user_id_id_0468c474_fk_Authentication_user_id'),
        PrimaryKeyConstraint('id', name='Balance_wallet_pkey'),
        Index('Balance_wallet_created_by_id_f05bee2f', 'created_by_id'),
        Index('Balance_wallet_user_id_id_0468c474', 'user_id_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    wallet_name: Mapped[str] = mapped_column(String(50))
    wallet_id: Mapped[Optional[str]] = mapped_column(String)
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    user_id_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[created_by_id], back_populates='Balance_wallet')
    user_id: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[user_id_id], back_populates='Balance_wallet_')
    Balance_walletcurrency: Mapped[List['BalanceWalletcurrency']] = relationship('BalanceWalletcurrency', back_populates='wallet_id')


class MasterDataChecklimit(Base):
    __tablename__ = 'MasterData_checklimit'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='MasterData_checklimi_created_by_id_01b6ccad_fk_Authentic'),
        ForeignKeyConstraint(['distributor_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='MasterData_checklimi_distributor_id_5305abe5_fk_Authentic'),
        PrimaryKeyConstraint('id', name='MasterData_checklimit_pkey'),
        Index('MasterData_checklimit_created_by_id_01b6ccad', 'created_by_id'),
        Index('MasterData_checklimit_distributor_id_5305abe5', 'distributor_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    msisdn: Mapped[str] = mapped_column(String(13))
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    distributor_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[created_by_id], back_populates='MasterData_checklimit')
    distributor: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[distributor_id], back_populates='MasterData_checklimit_')


class MasterDataLastidstore(Base):
    __tablename__ = 'MasterData_lastidstore'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='MasterData_lastidsto_created_by_id_8e894191_fk_Authentic'),
        PrimaryKeyConstraint('id', name='MasterData_lastidstore_pkey'),
        Index('MasterData_lastidstore_created_by_id_8e894191', 'created_by_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    last_id: Mapped[int] = mapped_column(Integer)
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='MasterData_lastidstore')


class MasterDataMoviestarproducts(Base):
    __tablename__ = 'MasterData_moviestarproducts'
    __table_args__ = (
        ForeignKeyConstraint(['currency_id'], ['MasterData_currency.id'], deferrable=True, initially='DEFERRED', name='MasterData_moviestar_currency_id_c1f9357a_fk_MasterDat'),
        PrimaryKeyConstraint('id', name='MasterData_moviestarproducts_pkey'),
        Index('MasterData_moviestarproducts_currency_id_c1f9357a', 'currency_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    skuId: Mapped[str] = mapped_column(String(32))
    price: Mapped[float] = mapped_column(Double(53))
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    currency_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    currency: Mapped[Optional['MasterDataCurrency']] = relationship('MasterDataCurrency', back_populates='MasterData_moviestarproducts')


class MasterDataTfesverrorcodes(Base):
    __tablename__ = 'MasterData_tfesverrorcodes'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='MasterData_tfesverro_created_by_id_75692d2d_fk_Authentic'),
        PrimaryKeyConstraint('id', name='MasterData_tfesverrorcodes_pkey'),
        Index('MasterData_tfesverrorcodes_created_by_id_75692d2d', 'created_by_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    response_code: Mapped[str] = mapped_column(String(2))
    discription: Mapped[str] = mapped_column(Text)
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='MasterData_tfesverrorcodes')


class ProductsAltanproduct(Base):
    __tablename__ = 'Products_altanproduct'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Products_altanproduc_created_by_id_ed499968_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Products_altanproduct_pkey'),
        Index('Products_altanproduct_created_by_id_ed499968', 'created_by_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    name: Mapped[Optional[str]] = mapped_column(String(32))
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Products_altanproduct')


class ProductsProduct(Base):
    __tablename__ = 'Products_product'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Products_product_created_by_id_c058a02c_fk_Authentic'),
        ForeignKeyConstraint(['crn_id'], ['MasterData_currency.id'], deferrable=True, initially='DEFERRED', name='Products_product_crn_id_e14432c1_fk_MasterData_currency_id'),
        ForeignKeyConstraint(['vn_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Products_product_vn_id_52457f9e_fk_Authentication_user_id'),
        PrimaryKeyConstraint('id', name='Products_product_pkey'),
        Index('Products_product_created_by_id_c058a02c', 'created_by_id'),
        Index('Products_product_crn_id_e14432c1', 'crn_id'),
        Index('Products_product_vn_id_52457f9e', 'vn_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    pt: Mapped[int] = mapped_column(Integer)
    amt: Mapped[float] = mapped_column(Double(53))
    gb: Mapped[float] = mapped_column(Double(53))
    dp: Mapped[int] = mapped_column(Integer)
    nos: Mapped[int] = mapped_column(Integer)
    ic: Mapped[int] = mapped_column(Integer)
    oc: Mapped[int] = mapped_column(Integer)
    eso: Mapped[int] = mapped_column(Integer)
    Skuid: Mapped[str] = mapped_column(String(32))
    pdn: Mapped[str] = mapped_column(String(100))
    max_range: Mapped[int] = mapped_column(Integer)
    min_range: Mapped[int] = mapped_column(Integer)
    alias_name: Mapped[str] = mapped_column(String(100))
    bundle_fee: Mapped[float] = mapped_column(Double(53))
    vn_id: Mapped[int] = mapped_column(BigInteger)
    is_deleted: Mapped[bool] = mapped_column(Boolean)
    product: Mapped[Optional[str]] = mapped_column(String(10))
    product_category: Mapped[Optional[str]] = mapped_column(String)
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    crn_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[created_by_id], back_populates='Products_product')
    crn: Mapped[Optional['MasterDataCurrency']] = relationship('MasterDataCurrency', back_populates='Products_product')
    vn: Mapped['AuthenticationUser'] = relationship('AuthenticationUser', foreign_keys=[vn_id], back_populates='Products_product_')
    Products_pc: Mapped[List['ProductsPc']] = relationship('ProductsPc', back_populates='pid')
    Products_productbarcode: Mapped[List['ProductsProductbarcode']] = relationship('ProductsProductbarcode', back_populates='product')
    Products_topupdisplayamount: Mapped[List['ProductsTopupdisplayamount']] = relationship('ProductsTopupdisplayamount', back_populates='tu')


class TransactionBlockederrorresponse(Base):
    __tablename__ = 'Transaction_blockederrorresponse'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Transaction_blockede_created_by_id_3b0acd8e_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Transaction_blockederrorresponse_pkey'),
        Index('Transaction_blockederrorresponse_created_by_id_3b0acd8e', 'created_by_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    error_codes: Mapped[str] = mapped_column(String(20))
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Transaction_blockederrorresponse')


class TransactionReportdownloadhistory(Base):
    __tablename__ = 'Transaction_reportdownloadhistory'
    __table_args__ = (
        ForeignKeyConstraint(['user_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Transaction_reportdo_user_id_b6700078_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Transaction_reportdownloadhistory_pkey'),
        Index('Transaction_reportdownloadhistory_user_id_b6700078', 'user_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    report_name: Mapped[str] = mapped_column(String(255))
    downloaded_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    filters_used: Mapped[Optional[dict]] = mapped_column(JSONB)
    user_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    user: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Transaction_reportdownloadhistory')


class TransactionTransaction(Base):
    __tablename__ = 'Transaction_transaction'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Transaction_transact_created_by_id_3063bc46_fk_Authentic'),
        ForeignKeyConstraint(['distributor_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Transaction_transact_distributor_id_16abfa66_fk_Authentic'),
        ForeignKeyConstraint(['super_vendor_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Transaction_transact_super_vendor_id_686e7c47_fk_Authentic'),
        ForeignKeyConstraint(['vendor_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Transaction_transact_vendor_id_8bbc7567_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Transaction_transaction_pkey'),
        Index('Transaction_transaction_created_by_id_3063bc46', 'created_by_id'),
        Index('Transaction_transaction_distributor_id_16abfa66', 'distributor_id'),
        Index('Transaction_transaction_super_vendor_id_686e7c47', 'super_vendor_id'),
        Index('Transaction_transaction_vendor_id_8bbc7567', 'vendor_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    trans_id: Mapped[str] = mapped_column(String(250))
    msisdn: Mapped[str] = mapped_column(String(13))
    opr: Mapped[str] = mapped_column(String(32))
    distributor_request: Mapped[str] = mapped_column(JSONB)
    distributor_response: Mapped[str] = mapped_column(JSONB)
    ended_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    response_time: Mapped[float] = mapped_column(Double(53))
    webhook: Mapped[bool] = mapped_column(Boolean)
    client_transid: Mapped[Optional[str]] = mapped_column(String)
    dist_transid: Mapped[Optional[str]] = mapped_column(String)
    ven_transid: Mapped[Optional[str]] = mapped_column(String)
    cuy: Mapped[Optional[str]] = mapped_column(String(32))
    crn: Mapped[Optional[str]] = mapped_column(String(3))
    st: Mapped[Optional[int]] = mapped_column(Integer)
    amt: Mapped[Optional[float]] = mapped_column(Double(53))
    pid: Mapped[Optional[str]] = mapped_column(String(50))
    pcrn: Mapped[Optional[str]] = mapped_column(String(3))
    sid: Mapped[Optional[str]] = mapped_column(String(255))
    response: Mapped[Optional[str]] = mapped_column(Text)
    request_body: Mapped[Optional[str]] = mapped_column(Text)
    ra: Mapped[Optional[float]] = mapped_column(Double(53))
    uc: Mapped[Optional[str]] = mapped_column(String)
    fm: Mapped[Optional[float]] = mapped_column(Double(53))
    daam: Mapped[Optional[str]] = mapped_column(String)
    tx: Mapped[Optional[float]] = mapped_column(Double(53))
    cm: Mapped[Optional[float]] = mapped_column(Double(53))
    cr: Mapped[Optional[float]] = mapped_column(Double(53))
    vc: Mapped[Optional[str]] = mapped_column(String)
    ca: Mapped[Optional[float]] = mapped_column(Double(53))
    vaam: Mapped[Optional[str]] = mapped_column(String)
    fmc: Mapped[Optional[float]] = mapped_column(Double(53))
    cmc: Mapped[Optional[float]] = mapped_column(Double(53))
    txc: Mapped[Optional[float]] = mapped_column(Double(53))
    acm: Mapped[Optional[float]] = mapped_column(Double(53))
    status: Mapped[Optional[str]] = mapped_column(String)
    response_code: Mapped[Optional[str]] = mapped_column(String)
    response_message: Mapped[Optional[str]] = mapped_column(Text)
    vendor_response_msg: Mapped[Optional[str]] = mapped_column(Text)
    vendor_response_code: Mapped[Optional[str]] = mapped_column(Text)
    opening_balance: Mapped[Optional[float]] = mapped_column(Double(53))
    closing_balance: Mapped[Optional[float]] = mapped_column(Double(53))
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    distributor_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    vendor_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    closing_balance_adm_cm: Mapped[Optional[float]] = mapped_column(Double(53))
    closing_balance_adm_wall: Mapped[Optional[float]] = mapped_column(Double(53))
    closing_balance_fx: Mapped[Optional[float]] = mapped_column(Double(53))
    closing_balance_tx: Mapped[Optional[float]] = mapped_column(Double(53))
    opening_balance_adm_cm: Mapped[Optional[float]] = mapped_column(Double(53))
    opening_balance_adm_wall: Mapped[Optional[float]] = mapped_column(Double(53))
    opening_balance_fx: Mapped[Optional[float]] = mapped_column(Double(53))
    opening_balance_tx: Mapped[Optional[float]] = mapped_column(Double(53))
    effect_date: Mapped[Optional[str]] = mapped_column(String(100))
    vendor_response: Mapped[Optional[str]] = mapped_column(Text)
    amt_mxn: Mapped[Optional[float]] = mapped_column(Double(53))
    super_vendor_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    dist_response_time: Mapped[Optional[float]] = mapped_column(Double(53))
    telefonica_transid: Mapped[Optional[str]] = mapped_column(String)
    actual_response_time: Mapped[Optional[float]] = mapped_column(Double(53))
    tp_bn_time: Mapped[Optional[float]] = mapped_column(Double(53))

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[created_by_id], back_populates='Transaction_transaction')
    distributor: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[distributor_id], back_populates='Transaction_transaction_')
    super_vendor: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[super_vendor_id], back_populates='Transaction_transaction1')
    vendor: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[vendor_id], back_populates='Transaction_transaction2')


class TransactionTransactionapi(Base):
    __tablename__ = 'Transaction_transactionapi'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Transaction_transact_created_by_id_93b99531_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Transaction_transactionapi_pkey'),
        Index('Transaction_transactionapi_created_by_id_93b99531', 'created_by_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    operator: Mapped[str] = mapped_column(String(32))
    body: Mapped[str] = mapped_column(Text)
    production_url: Mapped[str] = mapped_column(String(200))
    development_url: Mapped[str] = mapped_column(String(200))
    token: Mapped[str] = mapped_column(Text)
    token_credential: Mapped[str] = mapped_column(Text)
    login_url: Mapped[str] = mapped_column(String(255))
    requests_url: Mapped[str] = mapped_column(String(255))
    login_body: Mapped[str] = mapped_column(Text)
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    request_body: Mapped[Optional[dict]] = mapped_column(JSONB)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Transaction_transactionapi')


class TransactionTransactionmxn(Base):
    __tablename__ = 'Transaction_transactionmxn'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Transaction_transact_created_by_id_dcfe671e_fk_Authentic'),
        ForeignKeyConstraint(['distributor_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Transaction_transact_distributor_id_911c0d56_fk_Authentic'),
        ForeignKeyConstraint(['super_vendor_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Transaction_transact_super_vendor_id_9931b440_fk_Authentic'),
        ForeignKeyConstraint(['vendor_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Transaction_transact_vendor_id_4eb8f53c_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Transaction_transactionmxn_pkey'),
        Index('Transaction_transactionmxn_created_by_id_dcfe671e', 'created_by_id'),
        Index('Transaction_transactionmxn_distributor_id_911c0d56', 'distributor_id'),
        Index('Transaction_transactionmxn_super_vendor_id_9931b440', 'super_vendor_id'),
        Index('Transaction_transactionmxn_vendor_id_4eb8f53c', 'vendor_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    trans_id: Mapped[str] = mapped_column(String(250))
    msisdn: Mapped[str] = mapped_column(String(13))
    opr: Mapped[str] = mapped_column(String(32))
    distributor_request: Mapped[str] = mapped_column(Text)
    distributor_response: Mapped[str] = mapped_column(Text)
    ended_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    response_time: Mapped[float] = mapped_column(Double(53))
    is_calculation: Mapped[int] = mapped_column(Integer)
    dist_transid: Mapped[Optional[str]] = mapped_column(String)
    ven_transid: Mapped[Optional[str]] = mapped_column(String)
    telefonica_transid: Mapped[Optional[str]] = mapped_column(String)
    crn: Mapped[Optional[str]] = mapped_column(String(3))
    st: Mapped[Optional[int]] = mapped_column(Integer)
    amt: Mapped[Optional[float]] = mapped_column(Double(53))
    pid: Mapped[Optional[str]] = mapped_column(String(50))
    pcrn: Mapped[Optional[str]] = mapped_column(String(3))
    response: Mapped[Optional[str]] = mapped_column(Text)
    request_body: Mapped[Optional[str]] = mapped_column(Text)
    uc: Mapped[Optional[str]] = mapped_column(String)
    status: Mapped[Optional[str]] = mapped_column(String)
    response_code: Mapped[Optional[str]] = mapped_column(String)
    response_message: Mapped[Optional[str]] = mapped_column(Text)
    vendor_response_msg: Mapped[Optional[str]] = mapped_column(Text)
    vendor_response_code: Mapped[Optional[str]] = mapped_column(Text)
    vendor_response: Mapped[Optional[str]] = mapped_column(Text)
    opening_balance: Mapped[Optional[float]] = mapped_column(Double(53))
    closing_balance: Mapped[Optional[float]] = mapped_column(Double(53))
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    distributor_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    super_vendor_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    vendor_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    sid: Mapped[Optional[str]] = mapped_column(String(255))
    ra: Mapped[Optional[float]] = mapped_column(Double(53))

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[created_by_id], back_populates='Transaction_transactionmxn')
    distributor: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[distributor_id], back_populates='Transaction_transactionmxn_')
    super_vendor: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[super_vendor_id], back_populates='Transaction_transactionmxn1')
    vendor: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[vendor_id], back_populates='Transaction_transactionmxn2')


class TransactionUnknownsubscriber(Base):
    __tablename__ = 'Transaction_unknownsubscriber'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Transaction_unknowns_created_by_id_7134fbf2_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Transaction_unknownsubscriber_pkey'),
        Index('Transaction_unknownsubscriber_created_by_id_7134fbf2', 'created_by_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    msisdn: Mapped[str] = mapped_column(String(13))
    vendor_response_msg: Mapped[str] = mapped_column(Text)
    vendor_response_code: Mapped[str] = mapped_column(Text)
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Transaction_unknownsubscriber')


class UtilsBlocknumber(Base):
    __tablename__ = 'Utils_blocknumber'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Utils_blocknumber_created_by_id_3548b53a_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Utils_blocknumber_pkey'),
        Index('Utils_blocknumber_created_by_id_3548b53a', 'created_by_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    msisdn: Mapped[str] = mapped_column(String(13))
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Utils_blocknumber')


class AccessTokenLog(Base):
    __tablename__ = 'access_token_log'
    __table_args__ = (
        ForeignKeyConstraint(['user_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='access_token_log_user_id_25fd440c_fk_Authentication_user_id'),
        PrimaryKeyConstraint('id', name='access_token_log_pkey'),
        Index('access_token_log_user_id_25fd440c', 'user_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    access_token: Mapped[str] = mapped_column(Text)
    balance: Mapped[float] = mapped_column(Double(53))
    currency: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    user_id: Mapped[int] = mapped_column(BigInteger)

    user: Mapped['AuthenticationUser'] = relationship('AuthenticationUser', back_populates='access_token_log')


class AuthPermission(Base):
    __tablename__ = 'auth_permission'
    __table_args__ = (
        ForeignKeyConstraint(['content_type_id'], ['django_content_type.id'], deferrable=True, initially='DEFERRED', name='auth_permission_content_type_id_2f476e4b_fk_django_co'),
        PrimaryKeyConstraint('id', name='auth_permission_pkey'),
        UniqueConstraint('content_type_id', 'codename', name='auth_permission_content_type_id_codename_01ab375a_uniq'),
        Index('auth_permission_content_type_id_2f476e4b', 'content_type_id')
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    content_type_id: Mapped[int] = mapped_column(Integer)
    codename: Mapped[str] = mapped_column(String(100))

    content_type: Mapped['DjangoContentType'] = relationship('DjangoContentType', back_populates='auth_permission')
    Authentication_user_user_permissions: Mapped[List['AuthenticationUserUserPermissions']] = relationship('AuthenticationUserUserPermissions', back_populates='permission')
    auth_group_permissions: Mapped[List['AuthGroupPermissions']] = relationship('AuthGroupPermissions', back_populates='permission')


class DjangoAdminLog(Base):
    __tablename__ = 'django_admin_log'
    __table_args__ = (
        CheckConstraint('action_flag >= 0', name='django_admin_log_action_flag_check'),
        ForeignKeyConstraint(['content_type_id'], ['django_content_type.id'], deferrable=True, initially='DEFERRED', name='django_admin_log_content_type_id_c4bce8eb_fk_django_co'),
        ForeignKeyConstraint(['user_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='django_admin_log_user_id_c564eba6_fk_Authentication_user_id'),
        PrimaryKeyConstraint('id', name='django_admin_log_pkey'),
        Index('django_admin_log_content_type_id_c4bce8eb', 'content_type_id'),
        Index('django_admin_log_user_id_c564eba6', 'user_id')
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    action_time: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    object_repr: Mapped[str] = mapped_column(String(200))
    action_flag: Mapped[int] = mapped_column(SmallInteger)
    change_message: Mapped[str] = mapped_column(Text)
    user_id: Mapped[int] = mapped_column(BigInteger)
    object_id: Mapped[Optional[str]] = mapped_column(Text)
    content_type_id: Mapped[Optional[int]] = mapped_column(Integer)

    content_type: Mapped[Optional['DjangoContentType']] = relationship('DjangoContentType', back_populates='django_admin_log')
    user: Mapped['AuthenticationUser'] = relationship('AuthenticationUser', back_populates='django_admin_log')


class DjangoApschedulerDjangojobexecution(Base):
    __tablename__ = 'django_apscheduler_djangojobexecution'
    __table_args__ = (
        ForeignKeyConstraint(['job_id'], ['django_apscheduler_djangojob.id'], deferrable=True, initially='DEFERRED', name='django_apscheduler_djangojobexecution_job_id_daf5090a_fk'),
        PrimaryKeyConstraint('id', name='django_apscheduler_djangojobexecution_pkey'),
        UniqueConstraint('job_id', 'run_time', name='unique_job_executions'),
        Index('django_apscheduler_djangojobexecution_job_id_daf5090a', 'job_id'),
        Index('django_apscheduler_djangojobexecution_run_time_16edd96b', 'run_time')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    status: Mapped[str] = mapped_column(String(50))
    run_time: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    job_id: Mapped[str] = mapped_column(String(255))
    duration: Mapped[Optional[decimal.Decimal]] = mapped_column(Numeric(15, 2))
    finished: Mapped[Optional[decimal.Decimal]] = mapped_column(Numeric(15, 2))
    exception: Mapped[Optional[str]] = mapped_column(String(1000))
    traceback: Mapped[Optional[str]] = mapped_column(Text)

    job: Mapped['DjangoApschedulerDjangojob'] = relationship('DjangoApschedulerDjangojob', back_populates='django_apscheduler_djangojobexecution')


class DjangoCeleryBeatPeriodictask(Base):
    __tablename__ = 'django_celery_beat_periodictask'
    __table_args__ = (
        CheckConstraint('expire_seconds >= 0', name='django_celery_beat_periodictask_expire_seconds_check'),
        CheckConstraint('priority >= 0', name='django_celery_beat_periodictask_priority_check'),
        CheckConstraint('total_run_count >= 0', name='django_celery_beat_periodictask_total_run_count_check'),
        ForeignKeyConstraint(['clocked_id'], ['django_celery_beat_clockedschedule.id'], deferrable=True, initially='DEFERRED', name='django_celery_beat_p_clocked_id_47a69f82_fk_django_ce'),
        ForeignKeyConstraint(['crontab_id'], ['django_celery_beat_crontabschedule.id'], deferrable=True, initially='DEFERRED', name='django_celery_beat_p_crontab_id_d3cba168_fk_django_ce'),
        ForeignKeyConstraint(['interval_id'], ['django_celery_beat_intervalschedule.id'], deferrable=True, initially='DEFERRED', name='django_celery_beat_p_interval_id_a8ca27da_fk_django_ce'),
        ForeignKeyConstraint(['solar_id'], ['django_celery_beat_solarschedule.id'], deferrable=True, initially='DEFERRED', name='django_celery_beat_p_solar_id_a87ce72c_fk_django_ce'),
        PrimaryKeyConstraint('id', name='django_celery_beat_periodictask_pkey'),
        UniqueConstraint('name', name='django_celery_beat_periodictask_name_key'),
        Index('django_celery_beat_periodictask_clocked_id_47a69f82', 'clocked_id'),
        Index('django_celery_beat_periodictask_crontab_id_d3cba168', 'crontab_id'),
        Index('django_celery_beat_periodictask_interval_id_a8ca27da', 'interval_id'),
        Index('django_celery_beat_periodictask_name_265a36b7_like', 'name'),
        Index('django_celery_beat_periodictask_solar_id_a87ce72c', 'solar_id')
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    task: Mapped[str] = mapped_column(String(200))
    args: Mapped[str] = mapped_column(Text)
    kwargs: Mapped[str] = mapped_column(Text)
    enabled: Mapped[bool] = mapped_column(Boolean)
    total_run_count: Mapped[int] = mapped_column(Integer)
    date_changed: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    description: Mapped[str] = mapped_column(Text)
    one_off: Mapped[bool] = mapped_column(Boolean)
    headers: Mapped[str] = mapped_column(Text)
    queue: Mapped[Optional[str]] = mapped_column(String(200))
    exchange: Mapped[Optional[str]] = mapped_column(String(200))
    routing_key: Mapped[Optional[str]] = mapped_column(String(200))
    expires: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    last_run_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    crontab_id: Mapped[Optional[int]] = mapped_column(Integer)
    interval_id: Mapped[Optional[int]] = mapped_column(Integer)
    solar_id: Mapped[Optional[int]] = mapped_column(Integer)
    start_time: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    priority: Mapped[Optional[int]] = mapped_column(Integer)
    clocked_id: Mapped[Optional[int]] = mapped_column(Integer)
    expire_seconds: Mapped[Optional[int]] = mapped_column(Integer)

    clocked: Mapped[Optional['DjangoCeleryBeatClockedschedule']] = relationship('DjangoCeleryBeatClockedschedule', back_populates='django_celery_beat_periodictask')
    crontab: Mapped[Optional['DjangoCeleryBeatCrontabschedule']] = relationship('DjangoCeleryBeatCrontabschedule', back_populates='django_celery_beat_periodictask')
    interval: Mapped[Optional['DjangoCeleryBeatIntervalschedule']] = relationship('DjangoCeleryBeatIntervalschedule', back_populates='django_celery_beat_periodictask')
    solar: Mapped[Optional['DjangoCeleryBeatSolarschedule']] = relationship('DjangoCeleryBeatSolarschedule', back_populates='django_celery_beat_periodictask')


class SilkProfile(Base):
    __tablename__ = 'silk_profile'
    __table_args__ = (
        ForeignKeyConstraint(['request_id'], ['silk_request.id'], deferrable=True, initially='DEFERRED', name='silk_profile_request_id_7b81bd69_fk_silk_request_id'),
        PrimaryKeyConstraint('id', name='silk_profile_pkey'),
        Index('silk_profile_request_id_7b81bd69', 'request_id'),
        Index('silk_profile_request_id_7b81bd69_like', 'request_id')
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    name: Mapped[str] = mapped_column(String(300))
    start_time: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    file_path: Mapped[str] = mapped_column(String(300))
    func_name: Mapped[str] = mapped_column(String(300))
    exception_raised: Mapped[bool] = mapped_column(Boolean)
    dynamic: Mapped[bool] = mapped_column(Boolean)
    end_time: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    time_taken: Mapped[Optional[float]] = mapped_column(Double(53))
    line_num: Mapped[Optional[int]] = mapped_column(Integer)
    end_line_num: Mapped[Optional[int]] = mapped_column(Integer)
    request_id: Mapped[Optional[str]] = mapped_column(String(36))

    request: Mapped[Optional['SilkRequest']] = relationship('SilkRequest', back_populates='silk_profile')
    silk_profile_queries: Mapped[List['SilkProfileQueries']] = relationship('SilkProfileQueries', back_populates='profile')


class SilkResponse(Base):
    __tablename__ = 'silk_response'
    __table_args__ = (
        ForeignKeyConstraint(['request_id'], ['silk_request.id'], deferrable=True, initially='DEFERRED', name='silk_response_request_id_1e8e2776_fk_silk_request_id'),
        PrimaryKeyConstraint('id', name='silk_response_pkey'),
        UniqueConstraint('request_id', name='silk_response_request_id_key'),
        Index('silk_response_id_dda88710_like', 'id'),
        Index('silk_response_request_id_1e8e2776_like', 'request_id')
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    status_code: Mapped[int] = mapped_column(Integer)
    raw_body: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    encoded_headers: Mapped[str] = mapped_column(Text)
    request_id: Mapped[str] = mapped_column(String(36))

    request: Mapped['SilkRequest'] = relationship('SilkRequest', back_populates='silk_response')


class SilkSqlquery(Base):
    __tablename__ = 'silk_sqlquery'
    __table_args__ = (
        ForeignKeyConstraint(['request_id'], ['silk_request.id'], deferrable=True, initially='DEFERRED', name='silk_sqlquery_request_id_6f8f0527_fk_silk_request_id'),
        PrimaryKeyConstraint('id', name='silk_sqlquery_pkey'),
        Index('silk_sqlquery_request_id_6f8f0527', 'request_id'),
        Index('silk_sqlquery_request_id_6f8f0527_like', 'request_id')
    )

    id: Mapped[int] = mapped_column(Integer, Identity(start=1, increment=1, minvalue=1, maxvalue=2147483647, cycle=False, cache=1), primary_key=True)
    query: Mapped[str] = mapped_column(Text)
    traceback: Mapped[str] = mapped_column(Text)
    identifier: Mapped[int] = mapped_column(Integer)
    start_time: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    end_time: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    time_taken: Mapped[Optional[float]] = mapped_column(Double(53))
    request_id: Mapped[Optional[str]] = mapped_column(String(36))
    analysis: Mapped[Optional[str]] = mapped_column(Text)

    request: Mapped[Optional['SilkRequest']] = relationship('SilkRequest', back_populates='silk_sqlquery')
    silk_profile_queries: Mapped[List['SilkProfileQueries']] = relationship('SilkProfileQueries', back_populates='sqlquery')


class AuthenticationUserUserPermissions(Base):
    __tablename__ = 'Authentication_user_user_permissions'
    __table_args__ = (
        ForeignKeyConstraint(['permission_id'], ['auth_permission.id'], deferrable=True, initially='DEFERRED', name='Authentication_user__permission_id_c2ed820d_fk_auth_perm'),
        ForeignKeyConstraint(['user_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Authentication_user__user_id_45a3bcfc_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Authentication_user_user_permissions_pkey'),
        UniqueConstraint('user_id', 'permission_id', name='Authentication_user_user_user_id_permission_id_ad8bf3db_uniq'),
        Index('Authentication_user_user_permissions_permission_id_c2ed820d', 'permission_id'),
        Index('Authentication_user_user_permissions_user_id_45a3bcfc', 'user_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    permission_id: Mapped[int] = mapped_column(Integer)

    permission: Mapped['AuthPermission'] = relationship('AuthPermission', back_populates='Authentication_user_user_permissions')
    user: Mapped['AuthenticationUser'] = relationship('AuthenticationUser', back_populates='Authentication_user_user_permissions')


class BalanceWalletcurrency(Base):
    __tablename__ = 'Balance_walletcurrency'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Balance_walletcurren_created_by_id_8049f8ac_fk_Authentic'),
        ForeignKeyConstraint(['wallet_id_id'], ['Balance_wallet.id'], deferrable=True, initially='DEFERRED', name='Balance_walletcurren_wallet_id_id_f1194a76_fk_Balance_w'),
        PrimaryKeyConstraint('id', name='Balance_walletcurrency_pkey'),
        Index('Balance_walletcurrency_created_by_id_8049f8ac', 'created_by_id'),
        Index('Balance_walletcurrency_wallet_id_id_f1194a76', 'wallet_id_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    currency: Mapped[Optional[str]] = mapped_column(String)
    amount: Mapped[Optional[float]] = mapped_column(Double(53))
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    wallet_id_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Balance_walletcurrency')
    wallet_id: Mapped[Optional['BalanceWallet']] = relationship('BalanceWallet', back_populates='Balance_walletcurrency')


class ProductsPc(Base):
    __tablename__ = 'Products_pc'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Products_pc_created_by_id_341af2c8_fk_Authentication_user_id'),
        ForeignKeyConstraint(['did_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Products_pc_did_id_70fdd3cb_fk_Authentication_user_id'),
        ForeignKeyConstraint(['pid_id'], ['Products_product.id'], deferrable=True, initially='DEFERRED', name='Products_pc_pid_id_0b34b51f_fk_Products_product_id'),
        ForeignKeyConstraint(['svid_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Products_pc_svid_id_59b759e3_fk_Authentication_user_id'),
        ForeignKeyConstraint(['vid_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Products_pc_vid_id_7b2e336f_fk_Authentication_user_id'),
        PrimaryKeyConstraint('id', name='Products_pc_pkey'),
        Index('Products_pc_created_by_id_341af2c8', 'created_by_id'),
        Index('Products_pc_did_id_70fdd3cb', 'did_id'),
        Index('Products_pc_pid_id_0b34b51f', 'pid_id'),
        Index('Products_pc_svid_id_59b759e3', 'svid_id'),
        Index('Products_pc_vid_id_7b2e336f', 'vid_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    cmn: Mapped[float] = mapped_column(Double(53))
    tx: Mapped[float] = mapped_column(Double(53))
    fm: Mapped[Optional[float]] = mapped_column(Double(53))
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    did_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    pid_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    vid_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    fr: Mapped[Optional[float]] = mapped_column(Double(53))
    svid_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[created_by_id], back_populates='Products_pc')
    did: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[did_id], back_populates='Products_pc_')
    pid: Mapped[Optional['ProductsProduct']] = relationship('ProductsProduct', back_populates='Products_pc')
    svid: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[svid_id], back_populates='Products_pc1')
    vid: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', foreign_keys=[vid_id], back_populates='Products_pc2')


class ProductsProductbarcode(Base):
    __tablename__ = 'Products_productbarcode'
    __table_args__ = (
        ForeignKeyConstraint(['product_id'], ['Products_product.id'], deferrable=True, initially='DEFERRED', name='Products_productbarc_product_id_8aee811b_fk_Products_'),
        ForeignKeyConstraint(['user_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Products_productbarc_user_id_aa87b2af_fk_Authentic'),
        PrimaryKeyConstraint('id', name='Products_productbarcode_pkey'),
        UniqueConstraint('mch_order_no', name='Products_productbarcode_mch_order_no_key'),
        Index('Products_productbarcode_mch_order_no_12b4d47a_like', 'mch_order_no'),
        Index('Products_productbarcode_product_id_8aee811b', 'product_id'),
        Index('Products_productbarcode_user_id_aa87b2af', 'user_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    amount: Mapped[float] = mapped_column(Double(53))
    adjusted_amount: Mapped[float] = mapped_column(Double(53))
    mch_order_no: Mapped[str] = mapped_column(String(50))
    product_id: Mapped[int] = mapped_column(BigInteger)
    barcode_url: Mapped[Optional[str]] = mapped_column(String(1000))
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    user_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    skuid: Mapped[Optional[str]] = mapped_column(String(20))
    order_id: Mapped[Optional[str]] = mapped_column(String(50))
    reference: Mapped[Optional[str]] = mapped_column(String(50))
    msisdn: Mapped[Optional[str]] = mapped_column(String(13))
    pt: Mapped[Optional[int]] = mapped_column(Integer)
    request_body: Mapped[Optional[str]] = mapped_column(Text)
    response_body: Mapped[Optional[str]] = mapped_column(Text)

    product: Mapped['ProductsProduct'] = relationship('ProductsProduct', back_populates='Products_productbarcode')
    user: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Products_productbarcode')


class ProductsTopupdisplayamount(Base):
    __tablename__ = 'Products_topupdisplayamount'
    __table_args__ = (
        ForeignKeyConstraint(['created_by_id'], ['Authentication_user.id'], deferrable=True, initially='DEFERRED', name='Products_topupdispla_created_by_id_76640229_fk_Authentic'),
        ForeignKeyConstraint(['tu_id'], ['Products_product.id'], deferrable=True, initially='DEFERRED', name='Products_topupdispla_tu_id_e700bffa_fk_Products_'),
        PrimaryKeyConstraint('id', name='Products_topupdisplayamount_pkey'),
        Index('Products_topupdisplayamount_created_by_id_76640229', 'created_by_id'),
        Index('Products_topupdisplayamount_tu_id_e700bffa', 'tu_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    uid: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True))
    da: Mapped[int] = mapped_column(Integer)
    tdn: Mapped[str] = mapped_column(String(32))
    tu_id: Mapped[int] = mapped_column(BigInteger)
    created_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    created_by: Mapped[Optional['AuthenticationUser']] = relationship('AuthenticationUser', back_populates='Products_topupdisplayamount')
    tu: Mapped['ProductsProduct'] = relationship('ProductsProduct', back_populates='Products_topupdisplayamount')


class AuthGroupPermissions(Base):
    __tablename__ = 'auth_group_permissions'
    __table_args__ = (
        ForeignKeyConstraint(['group_id'], ['auth_group.id'], deferrable=True, initially='DEFERRED', name='auth_group_permissions_group_id_b120cbf9_fk_auth_group_id'),
        ForeignKeyConstraint(['permission_id'], ['auth_permission.id'], deferrable=True, initially='DEFERRED', name='auth_group_permissio_permission_id_84c5c92e_fk_auth_perm'),
        PrimaryKeyConstraint('id', name='auth_group_permissions_pkey'),
        UniqueConstraint('group_id', 'permission_id', name='auth_group_permissions_group_id_permission_id_0cd325b0_uniq'),
        Index('auth_group_permissions_group_id_b120cbf9', 'group_id'),
        Index('auth_group_permissions_permission_id_84c5c92e', 'permission_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    group_id: Mapped[int] = mapped_column(Integer)
    permission_id: Mapped[int] = mapped_column(Integer)

    group: Mapped['AuthGroup'] = relationship('AuthGroup', back_populates='auth_group_permissions')
    permission: Mapped['AuthPermission'] = relationship('AuthPermission', back_populates='auth_group_permissions')


class SilkProfileQueries(Base):
    __tablename__ = 'silk_profile_queries'
    __table_args__ = (
        ForeignKeyConstraint(['profile_id'], ['silk_profile.id'], deferrable=True, initially='DEFERRED', name='silk_profile_queries_profile_id_a3d76db8_fk_silk_profile_id'),
        ForeignKeyConstraint(['sqlquery_id'], ['silk_sqlquery.id'], deferrable=True, initially='DEFERRED', name='silk_profile_queries_sqlquery_id_155df455_fk_silk_sqlquery_id'),
        PrimaryKeyConstraint('id', name='silk_profile_queries_pkey'),
        UniqueConstraint('profile_id', 'sqlquery_id', name='silk_profile_queries_profile_id_sqlquery_id_b2403d9b_uniq'),
        Index('silk_profile_queries_profile_id_a3d76db8', 'profile_id'),
        Index('silk_profile_queries_sqlquery_id_155df455', 'sqlquery_id')
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True)
    profile_id: Mapped[int] = mapped_column(Integer)
    sqlquery_id: Mapped[int] = mapped_column(Integer)

    profile: Mapped['SilkProfile'] = relationship('SilkProfile', back_populates='silk_profile_queries')
    sqlquery: Mapped['SilkSqlquery'] = relationship('SilkSqlquery', back_populates='silk_profile_queries')
