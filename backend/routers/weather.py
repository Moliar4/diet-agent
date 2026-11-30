"""天气数据 API 路由（多源异构数据采集 · 外部 API 源）。

提供：
- GET /api/weather/sports-advice  实时天气 + 户外/室内运动建议

未配置 WEATHER_API_KEY 时优雅降级（available=False + 原因说明），
前端可以据此隐藏天气卡片，不报错。
"""

from fastapi import APIRouter

from ..core.responses import ok
from ..core.weather_service import get_sports_advice

router = APIRouter(prefix="/api/weather", tags=["天气数据"])


@router.get("/sports-advice")
async def sports_advice():
    """实时天气 + 运动建议。

    数据源：和风天气 API（免费档）。融合逻辑：降水/大风/高低温
    直接决定推荐户外项目还是室内项目。
    """
    data = await get_sports_advice()
    return ok(data)
