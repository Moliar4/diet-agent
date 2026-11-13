from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.models import TastePreference, User
from ..core.responses import ok
from ..core.schemas import PreferencesIn
from ..core.security import get_current_user_id, require_self
from ..core.serializers import preference_dict

router = APIRouter(prefix="/api/preferences", tags=["口味偏好"])
legacy_router = APIRouter(prefix="/api/user", tags=["口味偏好-兼容"])

EDITABLE_FIELDS = [
    "preferred_flavors",
    "disliked_foods",
    "preferred_cuisines",
    "allergies",
    "cooking_time_limit",
    "difficulty_preference",
    "budget_level",
    "meal_count",
    "knee_injury",
]


def _get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user


def _upsert(db: Session, user_id: int, payload: PreferencesIn) -> TastePreference:
    _get_user(db, user_id)
    pref = (
        db.query(TastePreference)
        .filter(TastePreference.user_id == user_id)
        .first()
    )
    if not pref:
        pref = TastePreference(user_id=user_id)
        db.add(pref)

    data = payload.model_dump(exclude_unset=True)
    if "cuisines" in data:
        data["preferred_cuisines"] = data.pop("cuisines")
    if "flavors" in data:
        data["preferred_flavors"] = data.pop("flavors")

    for field, value in data.items():
        if field in EDITABLE_FIELDS:
            setattr(pref, field, value)

    for field in ("preferred_flavors", "disliked_foods", "preferred_cuisines", "allergies"):
        if getattr(pref, field) is None:
            setattr(pref, field, [])

    db.commit()
    db.refresh(pref)
    return pref


@router.get("/{user_id}")
def get_preferences(
    user_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    require_self(user_id, current_user_id)
    pref = (
        db.query(TastePreference)
        .filter(TastePreference.user_id == user_id)
        .first()
    )
    return ok(preference_dict(pref))


@router.post("/{user_id}")
@router.put("/{user_id}")
def save_preferences(
    user_id: int,
    payload: PreferencesIn,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    require_self(user_id, current_user_id)
    pref = _upsert(db, user_id, payload)
    return ok(preference_dict(pref), "偏好已保存")


@legacy_router.post("/preferences")
def save_preferences_legacy(
    payload: PreferencesIn,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    _upsert(db, current_user_id, payload)
    return ok(None, "保存成功")
