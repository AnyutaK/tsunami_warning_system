
from fastapi import APIRouter

from backend.services.warning_service import (
    fetch_all_bulletins
)

router = APIRouter(
    prefix="/warnings",
    tags=["Official Tsunami Bulletins"]
)


@router.get("/")
def get_bulletins():
    return fetch_all_bulletins()
