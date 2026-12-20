"""
Fill an empty database with realistic demo data for the viva / presentations.

    python manage.py seed_demo                 # create (skips if demo data exists)
    python manage.py seed_demo --reset         # remove old demo data first
    python manage.py seed_demo --password "Demo@12345"

Everything goes through the real services, so brackets, standings, prizes,
notifications and rankings are exactly what the app itself would produce.
"""
import random
from unittest.mock import patch
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.matches import services as ms
from apps.matches.models import Match
from apps.notifications.models import DisputeReport, Notification
from apps.prizes.services import set_rules
from apps.royale import services as rs
from apps.streaming.models import StreamLink
from apps.streaming.services import set_live
from apps.teams.models import Team, TeamMembership
from apps.tournaments import services as ts
from apps.tournaments.models import Tournament

PREFIX = "demo_"
MAPS = ["Erangel", "Miramar", "Sanhok", "Vikendi"]
TAGS = ["AceHunter", "NightFury", "ZeroGravity", "PixelWolf", "Blaze", "Vortex", "Ghostline", "Rampage", "Cipher", "Titan",
        "Nova", "Saber", "Echo", "Havoc", "Rogue", "Falcon", "Mirage", "Onyx", "Striker", "Viper", "Quill", "Raze", "Drift", "Jolt"]
TEAMS = [("Rawalpindi Raiders", "PUBG Mobile"), ("Margalla Wolves", "PUBG Mobile"), ("Capital Vipers", "PUBG Mobile"),
         ("FUUAST Phoenix", "PUBG Mobile"), ("Pindi Storm", "PUBG Mobile"), ("Blue Area Bears", "PUBG Mobile")]


class Command(BaseCommand):
    help = "Create demo users, teams and tournaments in every state."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete earlier demo data first.")
        parser.add_argument("--password", default="Demo@12345", help="Password for every demo account.")
        parser.add_argument("--yes-i-know", action="store_true", help="Allow running with DEBUG=False.")

    def handle(self, *args, **opts):
        if not settings.DEBUG and not opts["yes_i_know"]:
            raise CommandError("Refusing to add demo data with DEBUG=False (use --yes-i-know if you really mean it).")
        if opts["reset"]:
            self.reset()
        if User.objects.filter(username__startswith=PREFIX).exists():
            raise CommandError("Demo data already exists. Run with --reset to rebuild it.")
        self.rng = random.Random(2026)
        self.pw = opts["password"]
        # Seeding must not need Redis: skip the live socket pushes (rows are still stored).
        with patch("apps.notifications.services.group_send"), patch("apps.notifications.realtime.group_send"), \
                transaction.atomic():
            self.build()
        self.report()

    # ---------------------------------------------------------------- helpers
    def reset(self):
        from apps.tournaments.models import TournamentRegistration
        mine = Tournament.objects.filter(organizer__username__startswith=PREFIX)
        Match.objects.filter(tournament__in=mine).delete()
        TournamentRegistration.objects.filter(tournament__in=mine).delete()
        mine.delete()
        Team.objects.filter(name__in=[n for n, _ in TEAMS]).delete()
        n, _ = User.objects.filter(username__startswith=PREFIX).delete()
        self.stdout.write(f"Removed old demo data ({n} rows).")

    def user(self, name, role, full_name):
        u = User(username=PREFIX + name, email=f"{PREFIX}{name}@egs.local", full_name=full_name,
                 contact_number="03001234567", role=role, is_staff=(role == "ADMIN"))
        u.set_password(self.pw)
        u.save()
        return u

    def tournament(self, org, name, game, fmt, ptype, size, prize, *, seeding="RANDOM", days_to_start=5, team_size=5, desc="",
                   event_type="TOURNAMENT"):
        start = timezone.now() + timedelta(days=days_to_start)
        return Tournament.objects.create(
            name=name, game=game, format=fmt, participant_type=ptype, max_participants=size, max_team_size=team_size,
            prize_pool=prize, start_date=start, end_date=start + timedelta(days=2),
            registration_deadline=start - timedelta(hours=12), seeding_mode=seeding, organizer=org, event_type=event_type,
            description=desc or f"{name}: {game} {fmt.replace('_', ' ').title()}.")

    def enter(self, t, entrants):
        for e in entrants:
            if t.participant_type == "TEAM":
                ts.register_participant(t.pk, e.captain.user, team_id=e.pk)
            else:
                ts.register_participant(t.pk, e.user)

    def start_now(self, t):
        """Move the dates into the past so the event looks like it already started, then build the bracket."""
        Tournament.objects.filter(pk=t.pk).update(start_date=timezone.now() - timedelta(days=1),
                                                  registration_deadline=timezone.now() - timedelta(days=2))
        if t.format == "BATTLE_ROYALE":
            rs.start(t.pk, t.organizer, force=True, rng=self.rng)
        else:
            ms.generate_bracket(t.pk, t.organizer, force=True, rng=self.rng)
        t.refresh_from_db()

    def royale_games(self, t, per_day):
        """Play battle royale games: [4, 2] = four games on day 1, two on day 2. Stronger seeds finish higher on average."""
        regs = list(t.registrations.order_by("seed_number"))
        for day, n in enumerate(per_day, start=1):
            for _ in range(n):
                order = sorted(regs, key=lambda r: (r.seed_number or 99) + self.rng.uniform(-3.5, 3.5))
                rows = [{"registration": r.pk, "placement": i,
                         "kills": max(0, self.rng.randint(0, 6) - i // 2 + (3 if i == 1 else 0))} for i, r in enumerate(order, 1)]
                rs.submit_game(t.pk, t.organizer, rows, day=day, map_name=self.rng.choice(MAPS))

    def playable(self, t):
        return list(t.matches.filter(status__in=["UPCOMING", "LIVE"], participant_a__isnull=False, participant_b__isnull=False)
                    .select_related("participant_a", "participant_b").order_by("bracket_type", "round_number", "match_number"))

    def play(self, t, limit=None):
        """Better seed wins about 80% of the time, with believable scores."""
        done = 0
        while (matches := self.playable(t)) and (limit is None or done < limit):
            m = matches[0]
            a, b = m.participant_a, m.participant_b
            fav, dog = (a, b) if a.seed_number < b.seed_number else (b, a)
            winner = fav if self.rng.random() < 0.8 else dog
            w, l = self.rng.randint(8, 16), self.rng.randint(0, 7)
            sa, sb = (w, l) if winner.pk == a.pk else (l, w)
            ms.submit_result(m.pk, t.organizer, winner.pk, sa, sb)
            done += 1
            t.refresh_from_db()
        return done

    def prizes(self, t, split):
        set_rules(t, t.organizer, [{"placement": i, "percentage": p} for i, p in enumerate(split, 1)])

    # ------------------------------------------------------------------ data
    def build(self):
        self.org = self.user("organizer", "ORGANIZER", "Sara Khan")
        self.org2 = self.user("organizer2", "ORGANIZER", "Bilal Ahmed")
        self.viewer = self.user("viewer", "VIEWER", "Demo Viewer")
        self.players = []
        for i, tag in enumerate(TAGS, 1):
            u = self.user(f"p{i:02d}", "PLAYER", f"Player {i:02d}")
            prof = u.player_profile
            prof.in_game_name = tag
            prof.preferred_games = ["PUBG Mobile", self.rng.choice(["Free Fire", "Valorant", "COD Mobile"])]
            prof.save(update_fields=["in_game_name", "preferred_games"])
            self.players.append(prof)

        # six PUBG teams of four (captain = first player of each group)
        self.teams = []
        for i, (name, game) in enumerate(TEAMS):
            group = self.players[i * 4:(i + 1) * 4]
            team = Team.objects.create(name=name, game=game, captain=group[0])
            for j, p in enumerate(group):
                TeamMembership.objects.create(team=team, player=p, member_role="CAPTAIN" if j == 0 else "MEMBER")
            self.teams.append(team)

        P = self.players
        # 1. finished solo cup with prizes
        t1 = self.tournament(self.org, "FUUAST Open - Valorant", "Valorant", "SINGLE_ELIMINATION", "SOLO", 16, 50000,
                             desc="Our opening solo knockout. Winner takes half the pool.")
        self.enter(t1, P[:12])
        self.prizes(t1, [50, 30, 20])
        self.start_now(t1)
        StreamLink.objects.create(tournament=t1, platform="YOUTUBE", url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                                  channel_identifier="dQw4w9WgXcQ", streamer_name="EGS Replays", created_by=self.org)
        self.play(t1)
        self.t1 = t1

        # 2. ongoing PUBG Mobile points table: day 1 finished (4 games), day 2 has begun, a stream on air
        t2 = self.tournament(self.org, "Islamabad Esports Cup", "PUBG Mobile", "BATTLE_ROYALE", "TEAM", 8, 120000,
                             seeding="RANKED", desc="Two days, six games. Placement points plus 1 per kill; the team with most points wins.")
        self.enter(t2, self.teams)
        self.prizes(t2, [50, 25, 15, 10])
        self.start_now(t2)
        self.royale_games(t2, [4, 1])
        link = StreamLink.objects.create(tournament=t2, platform="TWITCH", url="https://www.twitch.tv/egs_official",
                                         channel_identifier="egs_official", streamer_name="EGS Official", created_by=self.org)
        set_live(link, True, 482)
        self.t2 = t2

        # 3. round robin, partly played
        t3 = self.tournament(self.org2, "Valorant Weekend Showdown", "Valorant", "ROUND_ROBIN", "SOLO", 6, 20000)
        self.enter(t3, P[6:12])
        self.start_now(t3)
        self.play(t3, limit=7)
        live3 = self.playable(t3)
        if live3:  # one knockout-style match is on right now
            ms.schedule_match(live3[0], self.org2, timezone.now() + timedelta(minutes=5), 60)
            ms.start_match(live3[0], self.org2)
        self.t3 = t3

        # 4. open for registration (solo)
        t4 = self.tournament(self.org2, "Free Fire Rookie League", "Free Fire", "BATTLE_ROYALE", "SOLO", 16, 15000, days_to_start=7)
        self.enter(t4, P[12:20])
        self.prizes(t4, [60, 40])
        self.t4 = t4

        # 5. open, empty, ranked
        self.t5 = self.tournament(self.org, "COD Mobile Spring Cup", "COD Mobile", "SINGLE_ELIMINATION", "SOLO", 32, 30000,
                                  seeding="RANKED", days_to_start=14)

        # 6. cancelled
        t6 = self.tournament(self.org2, "Weekend Warm-up (cancelled)", "Valorant", "SINGLE_ELIMINATION", "SOLO", 8, 5000, days_to_start=3)
        self.enter(t6, P[20:24])
        ts.cancel_tournament(t6, self.org2, True)

        # 7. finished PUBG Mobile cup over two days, with prizes
        t7 = self.tournament(self.org, "FUUAST PUBG Cup", "PUBG Mobile", "BATTLE_ROYALE", "TEAM", 8, 60000,
                             desc="Our first campus PUBG Mobile cup: two days, six games.")
        self.enter(t7, self.teams)
        self.prizes(t7, [50, 30, 20])
        self.start_now(t7)
        self.royale_games(t7, [3, 3])
        rs.finish(t7.pk, self.org, True)

        # 8. a finished scrim: practice, one day, nothing counts toward rankings
        t8 = self.tournament(self.org2, "Friday Night Scrims", "PUBG Mobile", "BATTLE_ROYALE", "TEAM", 8, 0,
                             event_type="SCRIM", desc="Practice lobby. Five games, one evening.")
        self.enter(t8, self.teams)
        self.start_now(t8)
        self.royale_games(t8, [5])
        rs.finish(t8.pk, self.org2, True)

        # a pending report for the admin to review and a few read notifications
        DisputeReport.objects.create(reporter=P[2].user, report_type="DISPUTE", tournament=t2,
                                     description="Opponent left the lobby before the round ended; please review the result.")
        ids = list(Notification.objects.filter(user=P[0].user).order_by("created_at").values_list("pk", flat=True)[:3])
        Notification.objects.filter(pk__in=ids).update(is_read=True)

    def report(self):
        w = self.stdout.write
        w(self.style.SUCCESS("Demo data ready."))
        w(f"  Password for every account: {self.pw}")
        w("  Admin     none (create yours: python manage.py create_admin --username NAME --email EMAIL)")
        w("  Organizer demo_organizer, demo_organizer2")
        w("  Player    demo_p01 .. demo_p24 (demo_p01 is captain of Rawalpindi Raiders)")
        w("  Viewer    demo_viewer")
        w(f"  Tournaments: {Tournament.objects.filter(organizer__username__startswith=PREFIX).count()} "
          f"(3 completed incl. 1 scrim, 2 ongoing, 2 upcoming, 1 cancelled) · matches: {Match.objects.count()}")
