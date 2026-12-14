"""Notifications, retries, admin alerts and reports (SRS-113..SRS-120)."""
from unittest import mock

import pytest
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.urls import reverse
from rest_framework_simplejwt.tokens import AccessToken

from apps.notifications import services, tasks
from apps.notifications.models import DisputeReport, Notification


@pytest.mark.django_db
class TestStoreAndApi:
    def test_notify_stores_row(self, make_user):
        u = make_user("anna")
        services.notify(u, "TEAM", "Hi", "Hello")
        n = Notification.objects.get(user=u, title="Hi")
        assert not n.is_read and n.delivery_status == "PENDING"  # SRS-113

    def test_list_only_mine_with_unread_count_and_filter(self, make_user, client_for):
        a, b = make_user("anna"), make_user("bob")
        for i in range(3):
            services.notify(a, "TEAM", f"n{i}", "m")
        services.notify(b, "TEAM", "other", "m")
        api = client_for(a)
        res = api.get(reverse("notification-list"))
        assert res.status_code == 200 and res.data["unread_count"] == 3 and res.data["count"] == 3  # SRS-114
        assert [r["title"] for r in res.data["results"]] == ["n2", "n1", "n0"]  # newest first
        nid = res.data["results"][0]["id"]
        assert api.post(reverse("notification-read", args=[nid])).status_code == 200  # SRS-115
        assert api.get(reverse("notification-list"), {"unread": "true"}).data["count"] == 2

    def test_cannot_read_someone_elses(self, make_user, client_for):
        a, b = make_user("anna"), make_user("bob")
        n = services.notify(b, "TEAM", "private", "m")
        assert client_for(a).post(reverse("notification-read", args=[n.pk])).status_code == 404

    def test_read_all_and_auth_required(self, make_user, client_for):
        from rest_framework.test import APIClient
        a = make_user("anna")
        services.notify(a, "TEAM", "x", "m")
        services.notify(a, "TEAM", "y", "m")
        res = client_for(a).post(reverse("notification-read-all"))
        assert res.data["updated"] == 2
        assert APIClient().get(reverse("notification-list")).status_code == 401


@pytest.mark.django_db
class TestDeliveryAndRetry:
    def test_delivered_after_commit(self, make_user, django_capture_on_commit_callbacks):
        u = make_user("anna")
        with django_capture_on_commit_callbacks(execute=True):
            n = services.notify(u, "TEAM", "Hi", "m")
        n.refresh_from_db()
        assert n.delivery_status == "DELIVERED"

    def test_failed_push_is_marked_and_retry_scheduled(self, make_user, django_capture_on_commit_callbacks):
        u = make_user("anna")
        with mock.patch.object(services, "push", side_effect=RuntimeError("redis down")), \
                mock.patch("apps.notifications.tasks.retry_notification.apply_async") as sched:
            with django_capture_on_commit_callbacks(execute=True):
                n = services.notify(u, "TEAM", "Hi", "m")
        n.refresh_from_db()
        assert n.delivery_status == "FAILED"
        sched.assert_called_once()

    def test_retry_task_succeeds_later(self, make_user):
        u = make_user("anna")
        n = Notification.objects.create(user=u, category="X", title="t", message="m", delivery_status="FAILED")
        tasks.retry_notification.apply(args=[n.pk]).get()
        n.refresh_from_db()
        assert n.delivery_status == "DELIVERED" and n.retry_count == 1

    def test_retry_task_keeps_failing_then_gives_up(self, make_user):
        u = make_user("anna")
        n = Notification.objects.create(user=u, category="X", title="t", message="m", delivery_status="FAILED")
        with mock.patch.object(tasks, "push", side_effect=RuntimeError("down")):
            res = tasks.retry_notification.apply(args=[n.pk])
        n.refresh_from_db()
        assert n.delivery_status == "FAILED" and n.retry_count >= 1
        assert res.failed() or res.successful()  # raised retry/exhausted, never lost silently


@pytest.mark.django_db
class TestEventsCreateNotifications:
    def test_admin_alerts_for_new_user_and_tournament(self, make_user, make_tournament):
        admin = make_user("boss", role="ADMIN")
        org = make_user("org", role="ORGANIZER")
        make_user("newbie")
        make_tournament(org, name="Fresh Cup")
        titles = set(Notification.objects.filter(user=admin).values_list("title", flat=True))
        assert {"New user registered", "New tournament"} <= titles  # SRS-120

    def test_cancel_and_reschedule_alert_participants(self, make_user, make_tournament, add_players, client_for):
        from datetime import timedelta
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        regs = add_players(t, 2)
        api = client_for(org)
        new_start = (t.start_date + timedelta(days=1)).isoformat()
        assert api.patch(reverse("tournament-detail", args=[t.pk]), {"start_date": new_start}, format="json").status_code == 200
        assert Notification.objects.filter(title="Tournament rescheduled").count() == 2  # SRS-117
        api.post(reverse("tournament-cancel", args=[t.pk]), {"confirm": True}, format="json")
        assert Notification.objects.filter(title="Tournament cancelled").count() == 2

    def test_bracket_and_schedule_alerts(self, make_user, make_tournament, add_players):
        from apps.matches import services as ms
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 4)
        ms.generate_bracket(t.pk, org, force=True)
        assert Notification.objects.filter(title="Bracket ready").count() == 4  # SRS-116


@pytest.mark.django_db
class TestDisputeReports:
    def payload(self, **kw):
        base = {"report_type": "ISSUE", "description": "The scoreboard did not update for an hour."}
        return {**base, **kw}

    def test_create_notifies_admins(self, make_user, client_for):
        admin, anna = make_user("boss", role="ADMIN"), make_user("anna")
        res = client_for(anna).post(reverse("dispute-report-list"), self.payload(), format="json")
        assert res.status_code == 201
        assert Notification.objects.filter(user=admin, title__icontains="report").exists()  # SRS-119

    def test_validation(self, make_user, client_for):
        anna = make_user("anna")
        api = client_for(anna)
        url = reverse("dispute-report-list")
        assert api.post(url, self.payload(description="short"), format="json").status_code == 400
        assert api.post(url, self.payload(report_type="FLAGGED_ACCOUNT"), format="json").status_code == 400
        assert api.post(url, self.payload(report_type="FLAGGED_ACCOUNT", flagged_username="ghost"), format="json").status_code == 400
        assert api.post(url, self.payload(report_type="DISPUTE"), format="json").status_code == 400
        make_user("cheater")
        ok = api.post(url, self.payload(report_type="FLAGGED_ACCOUNT", flagged_username="cheater"), format="json")
        assert ok.status_code == 201 and ok.data["report"]["flagged_user_username"] == "cheater"

    def test_users_see_only_own_admin_sees_all_and_reviews(self, make_user, client_for):
        admin, anna, bob = make_user("boss", role="ADMIN"), make_user("anna"), make_user("bob")
        client_for(anna).post(reverse("dispute-report-list"), self.payload(), format="json")
        client_for(bob).post(reverse("dispute-report-list"), self.payload(), format="json")
        assert client_for(anna).get(reverse("dispute-report-list")).data["count"] == 1
        api = client_for(admin)
        listing = api.get(reverse("dispute-report-list"))
        assert listing.data["count"] == 2
        rid = listing.data["results"][0]["id"]
        url = reverse("dispute-report-detail", args=[rid])
        assert client_for(anna).patch(url, {"status": "RESOLVED"}, format="json").status_code == 403
        res = api.patch(url, {"status": "RESOLVED", "admin_note": "Fixed."}, format="json")
        assert res.status_code == 200 and res.data["report"]["reviewed_by_username"] == "boss"
        assert api.patch(url, {"status": "DISMISSED"}, format="json").status_code == 400  # already reviewed
        assert DisputeReport.objects.get(pk=rid).reviewed_at is not None
        assert Notification.objects.filter(title="Your report was reviewed").exists()


APP = None


def ws_app():
    from config.asgi import application
    return application


HEADERS = [(b"origin", b"http://localhost")]


@pytest.mark.django_db(transaction=True)
class TestWebSockets:
    def test_notification_stream_requires_valid_token_and_receives_push(self, make_user):
        u = make_user("anna")
        token = str(AccessToken.for_user(u))

        async def run():
            bad = WebsocketCommunicator(ws_app(), "/ws/notifications/", headers=HEADERS)
            ok, code = await bad.connect()
            assert not ok  # anonymous is refused
            good = WebsocketCommunicator(ws_app(), f"/ws/notifications/?token={token}", headers=HEADERS)
            ok, _ = await good.connect()
            assert ok
            from asgiref.sync import sync_to_async
            await sync_to_async(lambda: services.deliver(services.notify(u, "TEAM", "Ping", "Hello").pk))()
            msg = await good.receive_json_from(timeout=3)
            assert msg["type"] == "notification" and msg["payload"]["title"] == "Ping"
            await good.disconnect()

        async_to_sync(run)()

    def test_garbage_token_is_refused(self):
        async def run():
            c = WebsocketCommunicator(ws_app(), "/ws/notifications/?token=abc.def.ghi", headers=HEADERS)
            ok, _ = await c.connect()
            assert not ok
        async_to_sync(run)()

    def test_tournament_channel_is_public_and_gets_result_events(self, make_user, make_tournament, add_players):
        from asgiref.sync import sync_to_async
        from apps.matches import services as ms
        org = make_user("org", role="ORGANIZER")
        t = make_tournament(org)
        add_players(t, 2)

        async def run():
            c = WebsocketCommunicator(ws_app(), f"/ws/tournaments/{t.pk}/", headers=HEADERS)
            ok, _ = await c.connect()
            assert ok  # no token needed (SRS-101)
            await sync_to_async(lambda: ms.generate_bracket(t.pk, org, force=True))()
            msg = await c.receive_json_from(timeout=3)
            assert msg["type"] == "updated" and "bracket" in msg["scope"]
            await c.disconnect()

        async_to_sync(run)()
