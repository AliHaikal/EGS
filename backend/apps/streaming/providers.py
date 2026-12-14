"""Live checks against the YouTube Data API v3 and Twitch Helix (SRS-97, SRS-98).

With no API keys configured these return None and the app runs in mock mode:
the organizer toggles LIVE by hand (see `StreamViewSet.toggle_mock_live`).
"""
import logging
import time

import requests
from django.conf import settings

from .urlparse import parse_stream_url

logger = logging.getLogger("egs.streaming")
TIMEOUT = 6
_twitch_token = {"value": None, "expires": 0.0}


def api_configured(platform: str) -> bool:
    if platform == "YOUTUBE":
        return bool(settings.YOUTUBE_API_KEY)
    if platform == "TWITCH":
        return bool(settings.TWITCH_CLIENT_ID and settings.TWITCH_CLIENT_SECRET)
    return False


def check(link) -> tuple[bool, int] | None:
    """Return (is_live, viewers) or None when no real API applies or the call failed."""
    if not api_configured(link.platform):
        return None
    try:
        p = parse_stream_url(link.url)
        if link.platform == "YOUTUBE":
            return _youtube(p)
        if link.platform == "TWITCH":
            return _twitch(p.identifier)
    except Exception:
        logger.warning("live check failed for stream %s", link.pk, exc_info=True)
    return None


def _youtube(p) -> tuple[bool, int] | None:
    base = "https://www.googleapis.com/youtube/v3"
    key = settings.YOUTUBE_API_KEY
    if p.kind == "video":
        r = requests.get(f"{base}/videos", timeout=TIMEOUT,
                         params={"part": "liveStreamingDetails", "id": p.identifier, "key": key})
        r.raise_for_status()
        items = r.json().get("items", [])
        d = items[0].get("liveStreamingDetails", {}) if items else {}
        live = bool(d.get("actualStartTime")) and not d.get("actualEndTime")
        return live, int(d.get("concurrentViewers", 0)) if live else 0
    if p.kind == "channel":
        r = requests.get(f"{base}/search", timeout=TIMEOUT,
                         params={"part": "id", "channelId": p.identifier, "eventType": "live",
                                 "type": "video", "key": key})
        r.raise_for_status()
        items = r.json().get("items", [])
        if not items:
            return False, 0
        return _youtube(type(p)("YOUTUBE", "video", items[0]["id"]["videoId"]))
    return None  # @handles cannot be resolved without an extra quota-costly call


def _twitch_app_token() -> str:
    if _twitch_token["value"] and _twitch_token["expires"] > time.time() + 60:
        return _twitch_token["value"]
    r = requests.post("https://id.twitch.tv/oauth2/token", timeout=TIMEOUT, data={
        "client_id": settings.TWITCH_CLIENT_ID, "client_secret": settings.TWITCH_CLIENT_SECRET,
        "grant_type": "client_credentials"})
    r.raise_for_status()
    j = r.json()
    _twitch_token.update(value=j["access_token"], expires=time.time() + int(j.get("expires_in", 3600)))
    return _twitch_token["value"]


def _twitch(login: str) -> tuple[bool, int]:
    r = requests.get("https://api.twitch.tv/helix/streams", timeout=TIMEOUT, params={"user_login": login},
                     headers={"Client-ID": settings.TWITCH_CLIENT_ID,
                              "Authorization": f"Bearer {_twitch_app_token()}"})
    r.raise_for_status()
    data = r.json().get("data", [])
    return (True, int(data[0].get("viewer_count", 0))) if data else (False, 0)
