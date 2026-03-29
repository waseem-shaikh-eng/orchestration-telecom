from fastapi import Depends, HTTPException, status
from .auth import get_current_user  # this gives you the Django user object

async def AuthorizeDistributor(user=Depends(get_current_user)):
    if not user.is_authenticated:
        raise HTTPException(status_code=403, detail="User is not authenticated")

    # Optional: restrict to distributor role
    if getattr(user, "user_type", None) != 3:
        raise HTTPException(status_code=403, detail="Only distributors allowed")

    return user
