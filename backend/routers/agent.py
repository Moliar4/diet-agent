from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core import agent_service
from ..core.database import get_db
from ..core.models import HealthReport, TastePreference, User
from ..core.responses import ok
from ..core.schemas import AgentChatIn
from ..core.security import get_current_user_id, require_self
from ..core.serializers import report_dict

router = APIRouter(prefix="/api/agent", tags=["AI 营养师"])


@router.get("/status")
def agent_status():
    """返回 Agent 当前运行模式，便于确认是否已启用 LangGraph / LLM / 向量库。"""
    return ok(agent_service.status())


def _get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user


def _latest_report(db: Session, user_id: int) -> Optional[HealthReport]:
    return (
        db.query(HealthReport)
        .filter(HealthReport.user_id == user_id)
        .order_by(HealthReport.created_at.desc(), HealthReport.id.desc())
        .first()
    )


def _preference(db: Session, user_id: int) -> Optional[TastePreference]:
    return (
        db.query(TastePreference)
        .filter(TastePreference.user_id == user_id)
        .first()
    )


@router.post("/chat/{user_id}")
async def chat(
    user_id: int,
    payload: AgentChatIn,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    require_self(user_id, current_user_id)
    user = _get_user(db, user_id)

    report = _latest_report(db, user_id)
    preferences = _preference(db, user_id)
    result = await agent_service.chat(user, report, preferences, payload.message)
    answer = result.get("reply", "")

    return ok(
        {
            "reply": answer,
            "answer": answer,
            "sources": result.get("sources", []),
            "issues": result.get("issues", []),
            "agent": {
                "engine": result.get("engine"),
                "used_llm": result.get("used_llm", False),
            },
        },
        "回答完成",
    )


@router.post("/analyze/{user_id}")
async def analyze(
    user_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    require_self(user_id, current_user_id)
    user = _get_user(db, user_id)

    report = _latest_report(db, user_id)
    preferences = _preference(db, user_id)
    result = await agent_service.analyze(user, report, preferences)
    return ok(
        {
            "analysis": result.get("analysis", ""),
            "issues": result.get("issues", []),
            "report": report_dict(report),
            "sources": result.get("sources", []),
            "agent": {
                "engine": result.get("engine"),
                "used_llm": result.get("used_llm", False),
            },
        },
        "分析完成",
    )
