"""Existing staff authorization policy."""
from fastapi import Depends, HTTPException
from backend.middleware.authentication import get_current_user

def administrator(user=Depends(get_current_user)):
    if user.role!='admin':raise HTTPException(403,'Administrator access required.')
    return user
