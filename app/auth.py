from fastapi import Request, HTTPException, status, Depends
from jose import jwt, JWTError
import asyncio
from django.contrib.auth import get_user_model
from DistributorAPI.settings import SECRET_KEY
import logging


logger = logging.getLogger("auth")

ALGORITHM = "HS256"

User = get_user_model()


async def get_current_user(request: Request):
    logger.info("get_current_user")
    auth = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")

    token = auth.split(" ")[1]

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id") or payload.get("uid")  # match your token payload

        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")

        # Use Django ORM safely in async context
        user = await asyncio.to_thread(User.objects.get, id=user_id)

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    except User.DoesNotExist:
        raise HTTPException(status_code=404, detail="User not found")

    return user
