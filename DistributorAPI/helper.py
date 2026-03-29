from django.conf import settings
from twilio.rest import Client
from plivo import RestClient
from django.core.mail import EmailMultiAlternatives
from django.template.loader import get_template
import hashlib
from datetime import datetime, timedelta, time
from django.utils import timezone


def send_otp(otp, mobile):
    client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    message = client.messages.create(body=f'Latcom -> Your one time password is {otp}',
                                     from_=settings.TWILIO_PHONE_NO,
                                     to=mobile)
    return message.sid


def send_otp_by_plivo(otp, mobile):
    client = RestClient(settings.PLIVO_ACCOUNT_SID, settings.PLIVO_AUTH_TOKEN)
    message_created = client.messages.create(
        src='72728436367',
        dst=mobile,
        text=f'PLIVO -> Your one time password is {otp}',
    )
    return message_created.api_id


def call_for_otp_by_twilio(otp, mobile):
    client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    response = 'media/response.xml'
    with open(response, 'w+') as file:
        var = file.read()
        file.write(
            f'<?xml version="1.0" encoding="UTF-8"?><Response><Say loop="2">Hello,This is lock trust.Your Login One '
            f'Time Password Is:-  <prosody rate="70%"><say-as interpret-as="telephone"> '
            f'{otp}</say-as></prosody></Say></Response>')
    call = client.calls.create(
        to=mobile,
        from_=settings.TWILIO_PHONE_NO,
        url=settings.URL + response
    )
    return call.status


def send_email_otp(name, otp, email):
    message = {
        'user': name,
        'site_name': "MobileTopUp",
        'otp': otp,
    }
    mail_subject = "otp for MobileTopUp verification"
    plain_text = get_template('email/email_otp_template.txt').render(message)
    htmly = get_template('email/email_otp_template.html').render(message)

    msg = EmailMultiAlternatives(mail_subject, plain_text, settings.EMAIL_HOST_USER,
                                 [email])
    msg.attach_alternative(htmly, "text/html")
    msg.send()


def send_email(context, subject, tosend, html_template, txt_template):
    mail_subject = subject
    plain_text = get_template(txt_template).render(context)
    htmly = get_template(html_template).render(context)

    msg = EmailMultiAlternatives(mail_subject, plain_text, settings.EMAIL_HOST_USER,
                                 [tosend])
    msg.attach_alternative(htmly, "text/html")
    msg.send()


def is_valid_uuid(value):
    import uuid
    try:
        uuid.UUID(str(value))
        return True
    except ValueError:
        return False


def createAPI(username, dis_uid):
    hash_object = hashlib.sha256()
    data = username + str(datetime.now().timestamp()) + str(dis_uid)
    hash_object.update(bytes(data, 'utf-8'))
    hash_value = hash_object.hexdigest()
    return hash_value


def today():
    tdy = timezone.now().replace(hour=10, minute=0, second=0, microsecond=0)
    tomorrow = tdy + timedelta(days=1)
    today_start = datetime.combine(tdy, time())
    today_end = datetime.combine(tomorrow, time())
    return {"created_at__gte": today_start, "created_at__lte": today_end}


def exchange_rate_date():
    import pytz
    pacific = pytz.timezone(settings.TIME_ZONE)
    td = timezone.now().astimezone(pacific)
    if td.hour > 10:
        td = td.replace(hour=10, minute=0, microsecond=0, second=0)
        tomorrow = td + timedelta(days=1)
        return {"created_at__gte": td, "created_at__lte": tomorrow}
    else:
        td = td.replace(hour=10, minute=0, microsecond=0, second=0)
        yesterday = td - timedelta(days=1)
        return {"created_at__gte": yesterday, "created_at__lte": td}


def date_difference(data):
    tdy = datetime.strptime(data, '%Y-%m-%d').date()
    tomorrow = tdy + timedelta(1)
    today_start = datetime.combine(tdy, time())
    today_end = datetime.combine(tomorrow, time())
    return {"created_at__gte": today_start, "created_at__lte": today_end}


def find_key_in_nested_object(data, target_key):
    if isinstance(data, dict):
        if target_key in data:
            return data[target_key]
        for key, value in data.items():
            result = find_key_in_nested_object(value, target_key)
            if result is not None:
                return result
    elif isinstance(data, list):
        for item in data:
            result = find_key_in_nested_object(item, target_key)
            if result is not None:
                return result
    return None


def find_sub_string_key_in_nested_object(data, target_key):
    # Check if the data is a dictionary
    if isinstance(data, dict):
        for key, value in data.items():
            # Normalize keys to handle namespaces (remove prefixes)
            normalized_key = key.split(":")[-1]

            # If the normalized key matches the target_key, return the value
            if normalized_key == target_key.strip(':'):
                return value

            # Recursively check nested dictionaries/lists
            result = find_sub_string_key_in_nested_object(value, target_key)
            if result is not None:
                return result

    # If the data is a list (i.e., multiple items in the same level)
    elif isinstance(data, list):
        for item in data:
            result = find_sub_string_key_in_nested_object(item, target_key)
            if result is not None:
                return result

    # If nothing is found, return None
    return None
