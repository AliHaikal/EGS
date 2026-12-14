"""Recognise supported stream URLs and build embeds (SRS-95, SRS-96)."""
import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}
TWITCH_HOSTS = {"twitch.tv", "www.twitch.tv", "m.twitch.tv"}
STREAMLABS_HOSTS = {"streamlabs.com", "www.streamlabs.com"}
TWITCH_RESERVED = {"videos", "directory", "downloads", "jobs", "turbo", "settings", "p", "store", "subscriptions"}
YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
YT_CHANNEL = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
TWITCH_NAME = re.compile(r"^[A-Za-z0-9_]{3,25}$")
SL_NAME = re.compile(r"^[A-Za-z0-9_.-]{2,60}$")


class UnsupportedStream(ValueError):
    pass


@dataclass(frozen=True)
class Parsed:
    platform: str
    kind: str  # video | channel | handle
    identifier: str


def parse_stream_url(url: str) -> Parsed:
    u = urlparse((url or "").strip())
    host = (u.hostname or "").lower()
    if u.scheme != "https":
        raise UnsupportedStream("Stream links must start with https://")
    parts = [p for p in u.path.split("/") if p]

    if host in YOUTUBE_HOSTS:
        if host == "youtu.be" and len(parts) == 1 and YT_ID.match(parts[0]):
            return Parsed("YOUTUBE", "video", parts[0])
        if parts[:1] == ["watch"]:
            vid = (parse_qs(u.query).get("v") or [""])[0]
            if YT_ID.match(vid):
                return Parsed("YOUTUBE", "video", vid)
        if len(parts) == 2 and parts[0] in ("live", "embed") and YT_ID.match(parts[1]):
            return Parsed("YOUTUBE", "video", parts[1])
        if len(parts) == 2 and parts[0] == "channel" and YT_CHANNEL.match(parts[1]):
            return Parsed("YOUTUBE", "channel", parts[1])
        if len(parts) == 1 and parts[0].startswith("@") and len(parts[0]) > 2:
            return Parsed("YOUTUBE", "handle", parts[0])
        raise UnsupportedStream("Use a YouTube video, live, channel or @handle link.")
    if host in TWITCH_HOSTS:
        if len(parts) == 1 and TWITCH_NAME.match(parts[0]) and parts[0].lower() not in TWITCH_RESERVED:
            return Parsed("TWITCH", "channel", parts[0].lower())
        raise UnsupportedStream("Use a Twitch channel link like https://twitch.tv/yourname.")
    if host in STREAMLABS_HOSTS:
        if parts and SL_NAME.match(parts[-1]):
            return Parsed("STREAMLABS", "channel", parts[-1])
        raise UnsupportedStream("Use a Streamlabs channel link.")
    raise UnsupportedStream("Only YouTube, Twitch and Streamlabs links are supported.")


def embed_for(platform: str, kind: str, identifier: str) -> dict | None:
    """What the frontend needs to show a player; None means "link out only"."""
    if platform == "YOUTUBE" and kind == "video":
        return {"type": "iframe", "src": f"https://www.youtube.com/embed/{identifier}"}
    if platform == "YOUTUBE" and kind == "channel":
        return {"type": "iframe", "src": f"https://www.youtube.com/embed/live_stream?channel={identifier}"}
    if platform == "TWITCH":
        return {"type": "twitch", "channel": identifier}  # the page adds `parent=` itself
    return None
