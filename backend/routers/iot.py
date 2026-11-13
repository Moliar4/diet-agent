from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.models import IotState, User
from ..core.responses import ok
from ..core.schemas import IotSyncIn
from ..core.security import get_current_user_id

router = APIRouter(prefix="/api/iot", tags=["IoT 同步"])


def _get_state(db: Session, user_id: int) -> IotState:
    state = (
        db.query(IotState)
        .filter(IotState.user_id == user_id)
        .first()
    )
    if not state:
        state = IotState(user_id=user_id)
        db.add(state)
        db.commit()
        db.refresh(state)
    return state


@router.get("/today")
def today(
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    state = _get_state(db, current_user_id)
    return ok(
        {
            "weight": state.weight,
            "steps": state.steps,
            "last_sync_time": state.last_sync_time,
        }
    )


@router.post("/sync")
def sync(
    payload: IotSyncIn,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    state = _get_state(db, current_user_id)
    if payload.weight is not None:
        state.weight = payload.weight
        user = db.get(User, current_user_id)
        if user:
            user.weight_kg = payload.weight
    if payload.steps is not None:
        state.steps = payload.steps
    state.last_sync_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    db.commit()
    return ok(None, "同步成功")
