"""天气数据采集（和风天气 API）——多源异构数据采集的外部 API 通道。

采集链路
--------
和风天气 API（外部 API 数据源）→ weather_service 结构化 →
GET /api/weather/sports-advice 输出户外/室内运动建议。

这是项目「多源异构数据采集」中的第五种数据源（实时 API 类），
与图像（体检报告 OCR）、文本（对话抽取）、结构化（表单）、
时序（体重/运动日志）并列；融合点在运动建议：天气条件直接决定
推荐户外项目还是室内项目。

降级策略
--------
未配置 WEATHER_API_KEY 或接口异常时返回 available=False，
不抛异常、不阻塞其它功能——天气是增强信息，不是关键路径。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import httpx

from .config import PLACEHOLDER_KEYS, settings

# 恶劣天气关键词：命中即建议室内
_BAD_WEATHER_KEYWORDS = ("雨", "雪", "雷", "沙尘", "冰雹", "雾", "霾")


def _suggestion(text: str, temp: Optional[float], wind_scale: int) -> Dict[str, str]:
    """按天气要素给出户外/室内建议。返回 {"scene": outdoor|indoor, "message": 提示}。"""
    if any(k in text for k in _BAD_WEATHER_KEYWORDS):
        return {
            "scene": "indoor",
            "message": f"今天{text}，建议改做室内运动（力量训练、有氧操、瑜伽），雨天路滑不宜户外。",
        }
    if temp is not None and temp >= 35:
        return {
            "scene": "indoor",
            "message": f"今日 {temp:.0f}℃ 高温，户外运动请安排在清晨或傍晚，全程注意补水防中暑。",
        }
    if wind_scale >= 6:
        return {
            "scene": "indoor",
            "message": f"今日风力 {wind_scale} 级较强，户外骑行/跑步有风险，建议改室内训练。",
        }
    if temp is not None and temp <= 0:
        return {
            "scene": "outdoor",
            "message": f"今日 {temp:.0f}℃ 低温，户外运动注意保暖防滑，先充分热身再出门。",
        }
    return {
        "scene": "outdoor",
        "message": "今日天气适宜户外运动（快走、慢跑、骑行），运动前后记得补水、热身。",
    }


def _unavailable(reason: str) -> Dict[str, Any]:
    return {
        "available": False,
        "reason": reason,
        "weather": None,
        "advice": None,
    }


# GeoAPI 与天气 API 的域名规则：
# - 老版分离域名（WEATHER_BASE_URL 为 devapi/api.qweather.com）：GeoAPI 用 geoapi.qweather.com
# - 新版专属 API Host（控制台分配，如 abc123.re.qweather.com）：GeoAPI 路径为 {host}/geo/v2/city/lookup
def _geo_base_url() -> str:
    base = settings.WEATHER_BASE_URL.rstrip("/")
    if base.endswith("qweather.com"):
        return "https://geoapi.qweather.com"
    return f"{base}/geo"


async def resolve_city(city_name: str, key: str) -> Optional[str]:
    """把中文城市名解析成和风天气 location（"经度,纬度"）。解析失败返回 None。"""
    if not city_name.strip():
        return None
    try:
        async with httpx.AsyncClient(timeout=6) as client:
            resp = await client.get(
                f"{_geo_base_url()}/v2/city/lookup",
                params={"location": city_name.strip(), "key": key},
                headers={"Accept-Encoding": "gzip"},
            )
            payload = resp.json()
    except (httpx.HTTPError, ValueError):
        return None
    if str(payload.get("code")) != "200" or not payload.get("location"):
        return None
    loc = payload["location"][0]
    return f"{loc.get('lon')},{loc.get('lat')}"


async def get_sports_advice(city: Optional[str] = None) -> Dict[str, Any]:
    """拉取实时天气并融合成运动建议。任何异常都降级，不向上抛。

    city：用户所在城市（如「西安」）。优先用用户城市，解析失败或未传
    则回退到 WEATHER_LOCATION 配置（默认北京坐标）。
    """
    key = (settings.WEATHER_API_KEY or "").strip()
    if not key or key.lower() in PLACEHOLDER_KEYS:
        return _unavailable(
            "未配置 WEATHER_API_KEY（和风天气 https://dev.qweather.com 免费注册），"
            "配置后此接口自动生效"
        )

    location = settings.WEATHER_LOCATION
    resolved_city = None
    if city:
        resolved = await resolve_city(city, key)
        if resolved:
            location = resolved
            resolved_city = city.strip()
        # 解析失败不报错，静默回退默认城市

    try:
        async with httpx.AsyncClient(timeout=6) as client:
            resp = await client.get(
                f"{settings.WEATHER_BASE_URL.rstrip('/')}/v7/weather/now",
                params={
                    "location": location,  # 优先用户解析出的城市坐标，否则回退默认
                    "key": key,
                },
                headers={"Accept-Encoding": "gzip"},  # 和风天气 v7 要求 gzip
            )
            payload = resp.json()
    except (httpx.HTTPError, ValueError) as exc:
        return _unavailable(f"天气接口请求失败：{exc}")

    now = payload.get("now") or {}
    if str(payload.get("code")) != "200" or not now:
        return _unavailable(f"和风天气返回异常 code={payload.get('code')}")

    temp = _safe_float(now.get("temp"))
    wind_scale = _safe_int(now.get("windScale"), default=0)
    text = str(now.get("text", ""))
    scene, message = _suggestion(text, temp, wind_scale)

    return {
        "available": True,
        "location": location,
        "city": resolved_city,
        "weather": {
            "text": text,
            "temp": temp,
            "feels_like": _safe_float(now.get("feelsLike")),
            "wind_dir": now.get("windDir"),
            "wind_scale": wind_scale,
            "wind_speed": _safe_float(now.get("windSpeed")),
            "humidity": _safe_float(now.get("humidity")),
            "precip": _safe_float(now.get("precip")),
        },
        "advice": {
            "scene": scene,
            "message": message,
        },
        "obs_time": now.get("obsTime"),
    }


def _safe_float(value: Any) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default
