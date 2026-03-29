# main.py
import uuid
from typing import Optional

import httpx
import uvicorn
from django.utils import timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status, FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from pydantic_core import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
import json, xmltodict, requests
import os
import django
from sqlalchemy.orm import selectinload

from DistributorAPI.Constant import TFEMXN_B, TFEMXN_T, TFEMXN_Q

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "DistributorAPI.settings")
django.setup()

from app.database import get_async_db
from app.permissions import AuthorizeDistributor
from Transaction.helper import (
    update_error2,
    find_key_in_nested_object,
    exchange_rate_date, sendRequestTfeMxnTopup2, generate_random_string
)
from DistributorAPI.helper import find_sub_string_key_in_nested_object
from Transaction.Services import generate_unique_ven_transid, TfeMxn2Request
from app.auth import get_current_user

from app.models import ProductsPc, ProductsProduct, BalanceWalletcurrency, BalanceExchangerate, \
    TransactionTransactionmxn, TransactionTransactionapi, BalanceWallet

from Products.models import PC
from Balance.models import WalletCurrency, ExchangeRate


class TransactionCreateSchema(BaseModel):
    targetMSISDN: str = Field(..., max_length=13)
    operator: str
    country: str
    currency: str
    Amount: float
    productId: str
    skuID: str = Field(default="", max_length=255)
    service: int

    class Config:
        extra = "ignore"  # In case any unexpected fields are sent


class TransactionResponseSchema(BaseModel):
    uid: str
    trans_id: Optional[str]
    status: Optional[str]
    created_at: Optional[datetime]
    ven_transid: Optional[str]
    response_code: Optional[str]
    response_message: Optional[str]
    vendor_response_msg: Optional[str]
    vendor_response_code: Optional[str]
    dist_transid: Optional[str]
    ended_at: Optional[datetime]
    response_time: Optional[float]

    class Config:
        orm_mode = True
        from_attributes = True


router = APIRouter(prefix="/v2/api", tags=["Transactions"])


# Helper function implementation
async def currency_conversion(db: AsyncSession, from_crn: str, to_crn: str, amt: float):
    if from_crn == to_crn:
        return 1.0

    td = exchange_rate_date()
    result = await db.execute(
        select(BalanceExchangerate)
        .filter_by(fcn=from_crn, tcn=to_crn, **td)
        .order_by(BalanceExchangerate.created_at.desc())
    )
    ex = result.scalar_one_or_none()

    if not ex:
        raise HTTPException(status_code=404, detail="Exchange rate not found")
    return ex.tcr * amt


def exchange_rate_date():
    return {"created_at": datetime.utcnow().date()}


async def update_error2(code, message, tx):
    # Implement your error update logic
    tx.response_code = code
    tx.response_message = message


async def sendRequestTfeMxnBolton(instance: TransactionTransactionmxn, db):
    req = json.loads(instance.request_body)
    resp = json.loads(instance.response)
    query = select(TransactionTransactionapi).where(TransactionTransactionapi.operator == TFEMXN_B)
    result = await db.execute(query)
    result = result.scalar_one_or_none()
    body = result.body
    requests_url = result.requests_url
    uid_prefix = str(instance.uid).rsplit("-", 1)[0]
    timestamp_suffix = timezone.now().strftime("%y%m%d%H%M%S")  # 12-digit format

    final_uid = f"{uid_prefix}-{timestamp_suffix}"
    body = body.replace("[MessageID]", final_uid)
    body = body.replace("[MSISDN]", str(instance.msisdn))
    body = body.replace("[SKUID]", str(instance.sid))
    instance.request_body = body
    async with httpx.AsyncClient() as client:
        re = await client.post(f"{requests_url}/tfemexico1", data=str(body))
    # re = await requests.post(f"{requests_url}/tfemexico1", data=str(body),
    #                    headers={"Content-type": "application/text"})
    xml_api_res = re.content.decode('utf-8')
    req[TFEMXN_B] = body
    resp[TFEMXN_B] = xml_api_res
    instance.request_body = json.dumps(req)
    instance.response = json.dumps(resp)
    response = xmltodict.parse(xml_api_res)
    return response


async def sendRequestsTfeMxnTopup2(instance: TransactionTransactionmxn, db):
    req = json.loads(instance.request_body)
    resp = json.loads(instance.response)
    query = select(TransactionTransactionapi).where(TransactionTransactionapi.operator == TFEMXN_T)
    result = await db.execute(query)
    result = result.scalar_one_or_none()
    body = result.body
    requests_url = result.requests_url
    body = body.replace("[execId]", str(instance.uid))
    body = body.replace("[MSISDN]", str(instance.msisdn))
    # crn_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    timestamp_suffix = timezone.now().strftime("%y%m%d%H%M%S")
    body = body.replace("[crntime]", timestamp_suffix)

    body = body.replace("[AMOUNT]", str(instance.amt))
    instance.request_body = body

    async with httpx.AsyncClient(timeout=30.0) as client:  # 30 seconds
        re = await client.post(f"{requests_url}/tfemexico2", data=str(body))

    # Send request
    # re = requests.post(f"{requests_url}/tfemexico2", data=str(body),
    #                    headers={"Content-type": "application/text"})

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


async def sendRequestQuerySubs(instance: TransactionTransactionmxn, db):
    req = {}
    resp = {}
    query = select(TransactionTransactionapi).where(TransactionTransactionapi.operator == TFEMXN_Q)
    result_proxy = await db.execute(query)
    result = result_proxy.scalar_one_or_none()
    body = result.body
    requests_url = result.requests_url
    body = body.replace("[MSISDN]", str(instance.msisdn))
    # crn_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    timestamp_suffix = timezone.now().strftime("%y%m%d%H%M%S")
    body = body.replace("[crntime]", timestamp_suffix)
    async with httpx.AsyncClient() as client:
        re = await client.post(f"{requests_url}/tfemexico", data=str(body))
    xml_api_res = re.content.decode('utf-8')
    req[TFEMXN_Q] = body
    resp[TFEMXN_Q] = xml_api_res
    instance.request_body = json.dumps(req)
    instance.response = json.dumps(resp)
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
        raise HTTPException(status_code=200, detail={"code": appCode, "message": appMessage})


async def TfeMxn2Requests(original: TransactionTransactionmxn, db):
    if original.st == 1:
        cnt = await sendRequestTfeMxnBolton(original, db)
    if original.st == 2:
        cnt = await sendRequestsTfeMxnTopup2(original, db)

    operation_id = find_sub_string_key_in_nested_object(cnt, ":operationId") if original.st == 2 else \
        find_sub_string_key_in_nested_object(cnt, ":opId")
    response_code = find_sub_string_key_in_nested_object(find_sub_string_key_in_nested_object(cnt, ":opCost"),
                                                         '#text') if original.st == 1 else \
        find_sub_string_key_in_nested_object(find_sub_string_key_in_nested_object(cnt, ":cost"), ":exponent")

    if operation_id:
        original.ven_transid = operation_id
        original.status = "S"
        original.vendor_response_msg = "Success"
        original.vendor_response = response_code
        original.vendor_response_code = "0"
        original.response_code = "1"

    else:
        original.status = "F"
        # distributor.amount += original.amt
        # distributor.save()
        original.vendor_response_msg = (
                find_sub_string_key_in_nested_object(cnt, ":text") or
                find_sub_string_key_in_nested_object(cnt, "ns0:text") or
                "Vendor Error"
        )
        original.vendor_response_code = (
                find_sub_string_key_in_nested_object(cnt, ":exceptionId") or
                find_sub_string_key_in_nested_object(cnt, "ns0:exceptionId") or
                "999"
        )


@router.post("/tfemxn/", response_model=TransactionResponseSchema)
async def create_transaction(
        request: Request,
        tx_data: TransactionCreateSchema,
        db: AsyncSession = Depends(get_async_db),
        user=Depends(get_current_user),  # Type annotated
        _: None = Depends(AuthorizeDistributor)
):
    import os
    print(f"[PID {os.getpid()}] Handling transaction request")
    # Create transaction instance with correct model
    tx = TransactionTransactionmxn()
    tx.distributor_request = json.dumps(tx_data.dict())
    tx.request_body = {"": tx_data.dict()}

    try:
        sku_id = tx_data.skuID
        service = tx_data.service
        amount = tx_data.Amount
        msisdn = tx_data.targetMSISDN
        prod = tx_data.productId
        currency = tx_data.currency

        if not sku_id or service is None or amount is None or not msisdn:
            raise HTTPException(status_code=400, detail="Missing required fields")

        # Corrected query with proper relationships
        result = await db.execute(
            select(ProductsPc)
            .options(
                selectinload(ProductsPc.pid).selectinload(ProductsProduct.crn)
            )
            .where(ProductsPc.did_id == user.id)
            .join(ProductsPc.pid)
            .where(ProductsProduct.Skuid == sku_id)
            .where(ProductsProduct.pdn == prod)
        )
        product_pc = result.scalar_one_or_none()

        if not product_pc or not product_pc.pid:
            raise HTTPException(status_code=404, detail="Product not found")

        product = product_pc.pid
        amount = float(amount or 0)

        if service == 1:  # Plan service
            if amount != 0:
                raise HTTPException(status_code=400, detail="Plan service requires amount = 0")
            try:
                amount = product.amt  # Use amt attribute instead of price()
            except AttributeError:
                raise HTTPException(status_code=400, detail="Unable to get product price")
        elif service == 2 and amount <= 0:  # TopUp service
            raise HTTPException(status_code=400, detail="TopUp requires amount > 0")

        # Set transaction properties
        tx.pcrn = product.crn.prefix if product.crn else None
        tx.crn = currency
        tx.uid = str(uuid.uuid4())
        tx.trans_id = generate_random_string(10)
        tx.uc = "USD"
        tx.distributor_id = user.id
        tx.created_by_id = user.id
        tx.vendor_id = product_pc.vid_id
        tx.super_vendor_id = product_pc.svid_id
        tx.opr = "TELEFONICA"
        tx.ra = amount
        tx.msisdn = msisdn
        tx.sid = sku_id
        tx.pid = prod
        tx.created_at = datetime.utcnow()
        tx.st = service

        try:
            await sendRequestQuerySubs(tx, db)
        except HTTPException as e:
            await update_error2(e.status_code, e.detail, tx)
            await db.rollback()

            detail = e.detail if isinstance(e.detail, dict) else {"code": "ERR", "message": str(e.detail)}
            error_response = {
                "uid": str(tx.uid),
                "trans_id": tx.trans_id,
                "status": "F",
                "created_at": tx.created_at.timestamp(),
                "ven_transid": None,
                "response_code": None,
                "response_message": None,
                "vendor_response_code": detail.get("code"),
                "vendor_response_msg": detail.get("message"),
                "dist_transid": tx.dist_transid,
                "ended_at": datetime.utcnow().timestamp()
            }
            tx.distributor_response = json.dumps(error_response)
            return JSONResponse(content=error_response, status_code=e.status_code)

        # Get user's USD wallet currency
        wallet_result = await db.execute(
            select(BalanceWalletcurrency)
            .join(BalanceWallet, BalanceWallet.id == BalanceWalletcurrency.wallet_id_id)
            .where(BalanceWallet.user_id_id == user.id)
            .where(BalanceWalletcurrency.currency == "USD")
        )
        user_wallet_currency = wallet_result.scalar_one_or_none()

        if not user_wallet_currency:
            raise HTTPException(status_code=404, detail="USD wallet not found")

        # Handle currency conversion
        final_amount = amount
        if service == 2 and currency == "MXN":
            er = await currency_conversion(db, "USD", "MXN", amt=amount)
            final_amount = amount / er

        # Check balance
        if user_wallet_currency.amount < final_amount:
            raise HTTPException(status_code=400, detail="Insufficient funds")

        # Update balances
        tx.opening_balance = user_wallet_currency.amount
        user_wallet_currency.amount -= final_amount
        tx.closing_balance = user_wallet_currency.amount

        # Save wallet changes
        db.add(user_wallet_currency)

        try:
            # Get vendor's wallet
            vendor_result = await db.execute(
                select(BalanceWalletcurrency)
                .options(selectinload(BalanceWalletcurrency.wallet_id))
                .join(BalanceWallet, BalanceWallet.id == BalanceWalletcurrency.wallet_id_id)
                .where(BalanceWallet.user_id_id == tx.vendor_id)
                .where(BalanceWalletcurrency.currency == product.crn.prefix)
            )
            vendor_wallet = vendor_result.scalar_one_or_none()

            if not vendor_wallet:
                raise HTTPException(status_code=404, detail="Vendor wallet not found")

            # Process vendor request
            await TfeMxn2Requests(tx, db)
        except HTTPException as e:
            tx.status = "F"
            tx.response_message = str(e.detail)
            tx.ended_at = datetime.utcnow()
            db.add(tx)
            await db.commit()
            return JSONResponse(content={"error": "Vendor processing failed"}, status_code=400)
        # Finalize transaction
        tx.response_time = (datetime.utcnow() - tx.created_at).total_seconds()
        tx.ended_at = datetime.utcnow()
        tx.is_calculation = False
        data = {
            "uid": str(tx.uid),
            "trans_id": tx.trans_id,
            "status": tx.status,
            "created_at": tx.created_at.timestamp(),
            "ven_transid": tx.ven_transid,
            "response_code": tx.response_code,
            "response_message": tx.response_message,
            "vendor_response_msg": tx.vendor_response_msg,
            "vendor_response_code": tx.vendor_response_code,
            "dist_transid": tx.dist_transid,
            "ended_at": tx.ended_at.timestamp(),
            "response_time": tx.response_time,
        }
        tx.distributor_response = json.dumps(data)
        db.add(tx)
        await db.commit()

        return data

    except HTTPException as e:
        await update_error2(e.status_code, e.detail, tx)
        await db.rollback()
        return JSONResponse(content=tx.distributor_response, status_code=e.status_code)


@router.get("/health")
def health():
    return {"message": "🚀Congratulations! app is working"}


apps = FastAPI(debug=True)
apps.include_router(router)

if __name__ == "__main__":
    uvicorn.run(apps, host="0.0.0.0", port=8000)
