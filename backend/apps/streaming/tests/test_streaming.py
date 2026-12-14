"""Stream links, live status and alerts (SRS-94..SRS-104, SRS-118)."""
from unittest import mock

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.notifications.models import Notification
from apps.streaming import providers
from apps.streaming.models import StreamLink
from apps.streaming.urlparse import UnsupportedStream, embed_for, parse_stream_url

YT = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
TW = "https://www.twitch.tv/EGS_Official"


class TestUrlParser:
    @pytest.mark.parametrize("url,expected", [
        (YT, ("YOUTUBE", "video", "dQw4w9WgXcQ")),
        ("https://youtu.be/dQw4w9WgXcQ", ("YOUTUBE", "video", "dQw4w9WgXcQ")),
        ("https://www.youtube.com/live/dQw4w9WgXcQ", ("YOUTUBE", "video", "dQw4w9WgXcQ")),
        ("https://www.youtube.com/channel/UCabcdefghijklmnopqrstuv", ("YOUTUBE", "channel", "UCabcdefghijklmnopqrstuv")),
        ("https://www.youtube.com/@egsgaming", ("YOUTUBE", "handle", "@egsgaming")),
        (TW, ("TWITCH", "channel", "egs_official")),
        ("https://streamlabs.com/egs_live", ("STREAMLABS", "channel", "egs_live")),
    ])
    def test_valid(self, url, expected):
        p = parse_stream_url(url)
        assert (p.platform, p.kind, p.identifier) == expected  # SRS-95

    @pytest.mark.parametrize("url", [
        "", "not a url", "http://www.youtube.com/watch?v=dQw4w9WgXcQ", "https://vimeo.com/123",
        "https://www.youtube.com/watch?v=short", "https://www.twitch.tv/videos", "https://twitch.tv/",
        "https://evil.example/twitch.tv/ok_name", "https://www.twitch.tv.evil.com/abc123", "javascript:alert(1)",
    ])
    def test_invalid(self, url):
        with pytest.raises(UnsupportedStream):
            parse_stream_url(url)

    def test_embeds(self):
        assert embed_for("YOUTUBE", "video", "dQw4w9WgXcQ")["src"] == "https://www.youtube.com/embed/dQw4w9WgXcQ"
        assert embed_for("TWITCH", "channel", "x") == {"type": "twitch", "channel": "x"}
        assert embed_for("STREAMLABS", "channel", "x") is None
        assert embed_for("YOUTUBE", "handle", "@x") is None


@pytest.fixture
def setup(make_user, make_tournament, add_players):
    org = make_user("org", role="ORGANIZER")
    t = make_tournament(org)
    regs = add_players(t, 2)
    return org, t


@pytest.mark.django_db
class TestStreamApi:
    def test_organizer_links_stream_public_can_view(self, setup, client_for):
        org, t = setup
        res = client_for(org).post(reverse("stream-list"), {"tournament": t.pk, "url": YT, "streamer_name": "Caster"}, format="json")
        assert res.status_code == 201
        s = res.data["stream"]
        assert s["platform"] == "YOUTUBE" and s["embed"]["src"].endswith("dQw4w9WgXcQ") and not s["is_live"]  # SRS-94, SRS-96
        anon = APIClient().get(reverse("stream-list"), {"tournament": t.pk})  # SRS-101
        assert anon.status_code == 200 and anon.data["count"] == 1
        assert {"platform_label", "streamer_name", "viewer_count"} <= set(anon.data["results"][0])  # SRS-102

    def test_unsupported_and_duplicate(self, setup, client_for):
        org, t = setup
        api = client_for(org)
        bad = api.post(reverse("stream-list"), {"tournament": t.pk, "url": "https://vimeo.com/1"}, format="json")
        assert bad.status_code == 400 and "url" in bad.data
        api.post(reverse("stream-list"), {"tournament": t.pk, "url": TW}, format="json")
        assert api.post(reverse("stream-list"), {"tournament": t.pk, "url": TW}, format="json").status_code == 400

    def test_permissions(self, setup, make_user, client_for):
        org, t = setup
        payload = {"tournament": t.pk, "url": YT}
        assert APIClient().post(reverse("stream-list"), payload, format="json").status_code == 401
        assert client_for(make_user("anna")).post(reverse("stream-list"), payload, format="json").status_code == 403
        assert client_for(make_user("org2", role="ORGANIZER")).post(reverse("stream-list"), payload, format="json").status_code == 403
        assert client_for(make_user("boss", role="ADMIN")).post(reverse("stream-list"), payload, format="json").status_code == 201

    def test_match_must_belong_to_tournament(self, setup, make_tournament, make_user, client_for):
        from apps.matches import services as ms
        org, t = setup
        ms.generate_bracket(t.pk, org, force=True)
        other = make_tournament(org, name="Other")
        m = t.matches.first()
        api = client_for(org)
        bad = api.post(reverse("stream-list"), {"tournament": other.pk, "match": m.pk, "url": YT}, format="json")
        assert bad.status_code == 400 and "match" in bad.data
        ok = api.post(reverse("stream-list"), {"tournament": t.pk, "match": m.pk, "url": YT}, format="json")
        assert ok.status_code == 201
        assert APIClient().get(reverse("stream-list"), {"match": m.pk}).data["count"] == 1

    def test_patch_and_delete(self, setup, client_for, make_user):
        org, t = setup
        api = client_for(org)
        sid = api.post(reverse("stream-list"), {"tournament": t.pk, "url": YT}, format="json").data["stream"]["id"]
        url = reverse("stream-detail", args=[sid])
        res = api.patch(url, {"url": TW, "streamer_name": "New"}, format="json")  # SRS-104
        assert res.data["stream"]["platform"] == "TWITCH" and res.data["stream"]["streamer_name"] == "New"
        assert client_for(make_user("org2", role="ORGANIZER")).delete(url).status_code == 403
        assert api.delete(url).status_code == 200 and not StreamLink.objects.exists()

    def test_finished_tournament_is_locked(self, setup, client_for):
        org, t = setup
        t.status = "COMPLETED"
        t.save()
        assert client_for(org).post(reverse("stream-list"), {"tournament": t.pk, "url": YT}, format="json").status_code == 400


@pytest.mark.django_db
class TestLiveStatus:
    def make_link(self, t, org, client_for):
        return client_for(org).post(reverse("stream-list"), {"tournament": t.pk, "url": TW}, format="json").data["stream"]["id"]

    def test_mock_toggle_sets_live_badge_and_alerts_participants(self, setup, client_for):
        org, t = setup
        api = client_for(org)
        sid = self.make_link(t, org, client_for)
        res = api.post(reverse("stream-toggle-mock-live", args=[sid]), {"viewer_count": 250}, format="json")
        assert res.data["stream"]["is_live"] and res.data["stream"]["viewer_count"] == 250  # SRS-99
        assert Notification.objects.filter(title="Stream is live").count() == 2  # the two participants (SRS-118)
        api.post(reverse("stream-toggle-mock-live", args=[sid]), {}, format="json")  # back offline
        assert not StreamLink.objects.get(pk=sid).is_live
        api.post(reverse("stream-toggle-mock-live", args=[sid]), {"is_live": True}, format="json")
        api.post(reverse("stream-toggle-mock-live", args=[sid]), {"is_live": True}, format="json")
        assert Notification.objects.filter(title="Stream is live").count() == 4  # one alert per offline->live change, none while already live

    def test_mock_can_be_disabled(self, setup, client_for, settings):
        org, t = setup
        sid = self.make_link(t, org, client_for)
        settings.STREAMING_ALLOW_MOCK = False
        assert client_for(org).post(reverse("stream-toggle-mock-live", args=[sid])).status_code == 400

    def test_refresh_without_keys_is_rejected(self, setup, client_for):
        org, t = setup
        sid = self.make_link(t, org, client_for)
        assert client_for(org).post(reverse("stream-refresh", args=[sid])).status_code == 400

    def test_twitch_api_path_with_mocked_http(self, setup, client_for, settings):
        org, t = setup
        sid = self.make_link(t, org, client_for)
        settings.TWITCH_CLIENT_ID, settings.TWITCH_CLIENT_SECRET = "id", "secret"
        providers._twitch_token.update(value="tok", expires=9e12)
        resp = mock.Mock(status_code=200)
        resp.json.return_value = {"data": [{"viewer_count": 77}]}
        resp.raise_for_status.return_value = None
        with mock.patch.object(providers.requests, "get", return_value=resp) as get:
            res = client_for(org).post(reverse("stream-refresh", args=[sid]))  # SRS-98
        assert res.data["stream"]["is_live"] and res.data["stream"]["viewer_count"] == 77
        assert get.call_args.kwargs["params"] == {"user_login": "egs_official"}
        offline = mock.Mock(); offline.json.return_value = {"data": []}; offline.raise_for_status.return_value = None
        with mock.patch.object(providers.requests, "get", return_value=offline):
            res = client_for(org).post(reverse("stream-refresh", args=[sid]))
        assert not res.data["stream"]["is_live"]
        # mock switch is refused once a real API is configured for that platform
        assert client_for(org).post(reverse("stream-toggle-mock-live", args=[sid])).status_code == 400

    def test_youtube_video_api_path_with_mocked_http(self, setup, client_for, settings):
        org, t = setup
        sid = client_for(org).post(reverse("stream-list"), {"tournament": t.pk, "url": YT}, format="json").data["stream"]["id"]
        settings.YOUTUBE_API_KEY = "k"
        resp = mock.Mock(); resp.raise_for_status.return_value = None
        resp.json.return_value = {"items": [{"liveStreamingDetails": {"actualStartTime": "2026-01-01T00:00:00Z", "concurrentViewers": "42"}}]}
        with mock.patch.object(providers.requests, "get", return_value=resp):
            res = client_for(org).post(reverse("stream-refresh", args=[sid]))  # SRS-97
        assert res.data["stream"]["is_live"] and res.data["stream"]["viewer_count"] == 42

    def test_api_failure_keeps_previous_state(self, setup, client_for, settings):
        org, t = setup
        sid = self.make_link(t, org, client_for)
        client_for(org).post(reverse("stream-toggle-mock-live", args=[sid]))
        settings.TWITCH_CLIENT_ID, settings.TWITCH_CLIENT_SECRET = "id", "secret"
        providers._twitch_token.update(value="tok", expires=9e12)
        with mock.patch.object(providers.requests, "get", side_effect=providers.requests.ConnectionError("boom")):
            res = client_for(org).post(reverse("stream-refresh", args=[sid]))
        assert res.status_code == 200 and res.data["stream"]["is_live"]  # unchanged, no crash

    def test_celery_task_skips_when_no_keys(self, setup, client_for):
        from apps.streaming.tasks import refresh_streams
        org, t = setup
        self.make_link(t, org, client_for)
        assert refresh_streams.apply().get() == 0
