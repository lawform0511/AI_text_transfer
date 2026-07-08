from fastapi import APIRouter, HTTPException, Query

from app.services.delivery_service import get_user_delivery, list_user_deliveries

router = APIRouter(prefix="/api/deliveries", tags=["Deliveries"])


@router.get("")
def read_deliveries(limit: int = Query(default=50, ge=1, le=100), offset: int = Query(default=0, ge=0)):
    return list_user_deliveries(limit=limit, offset=offset)


@router.get("/{segment_id}")
def read_delivery(segment_id: str):
    delivery = get_user_delivery(segment_id)
    if not delivery:
        raise HTTPException(status_code=404, detail="발송된 결과를 찾을 수 없습니다.")
    return delivery
