from rest_framework import serializers, status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminOrOrganizer
from apps.tournaments.models import Tournament

from . import services


class RowSerializer(serializers.Serializer):
    registration = serializers.IntegerField()
    placement = serializers.IntegerField()
    kills = serializers.IntegerField(default=0)


class FinalRowSerializer(serializers.Serializer):
    registration = serializers.IntegerField()
    games = serializers.IntegerField(required=False)
    wwcd = serializers.IntegerField(required=False)
    placement_points = serializers.IntegerField(required=False)
    kill_points = serializers.IntegerField(required=False)
    total = serializers.IntegerField(required=False)


class FinalSerializer(serializers.Serializer):
    results = FinalRowSerializer(many=True)
    finish = serializers.BooleanField(default=False)


class GameSerializer(serializers.Serializer):
    day = serializers.IntegerField(default=1)
    map_name = serializers.CharField(required=False, allow_blank=True, default="", max_length=40)
    results = RowSerializer(many=True)


def _tournament(pk):
    t = Tournament.objects.filter(pk=pk).first()
    if t is None:
        raise NotFound("Tournament not found.")
    return t


class RoyaleView(APIView):
    """Public points table, game results and per-day standings (?day=2)."""

    permission_classes = [AllowAny]

    def get(self, request, pk):
        day = request.query_params.get("day")
        return Response(services.payload(_tournament(pk), int(day) if day and day.isdigit() else None))


class RoyaleStartView(APIView):
    permission_classes = [IsAdminOrOrganizer]

    def post(self, request, pk):
        _tournament(pk)
        services.start(pk, request.user, force=bool(request.data.get("force")))
        return Response({"message": "Event started.", **services.payload(_tournament(pk))}, status=status.HTTP_201_CREATED)


class RoyaleGamesView(APIView):
    permission_classes = [IsAdminOrOrganizer]

    def post(self, request, pk):
        _tournament(pk)
        s = GameSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        game = services.submit_game(pk, request.user, [dict(r) for r in d["results"]], d["day"], d["map_name"])
        return Response({"message": f"Game {game.number} saved. The points table is updated.", **services.payload(_tournament(pk))},
                        status=status.HTTP_201_CREATED)


class RoyaleGameDetailView(APIView):
    permission_classes = [IsAdminOrOrganizer]

    def put(self, request, pk, number):
        _tournament(pk)
        s = GameSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        services.submit_game(pk, request.user, [dict(r) for r in d["results"]], d["day"], d["map_name"], number=number)
        return Response({"message": f"Game {number} corrected.", **services.payload(_tournament(pk))})

    def delete(self, request, pk, number):
        _tournament(pk)
        services.delete_game(pk, request.user, number)
        return Response(status=status.HTTP_204_NO_CONTENT)


class RoyaleFinishView(APIView):
    permission_classes = [IsAdminOrOrganizer]

    def post(self, request, pk):
        _tournament(pk)
        services.finish(pk, request.user, confirmed=bool(request.data.get("confirm")))
        return Response({"message": "Event finished. Final standings are locked.", **services.payload(_tournament(pk))})


class RoyaleFinalTableView(APIView):
    """Offline events: type the final table once (optionally finishing the event in the same step)."""

    permission_classes = [IsAdminOrOrganizer]

    def post(self, request, pk):
        _tournament(pk)
        s = FinalSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        services.submit_final_table(pk, request.user, [dict(r) for r in d["results"]], d["finish"])
        msg = "Final table saved and the event finished." if d["finish"] else "Final table saved."
        return Response({"message": msg, **services.payload(_tournament(pk))}, status=status.HTTP_201_CREATED)

    def delete(self, request, pk):
        _tournament(pk)
        services.delete_final_table(pk, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
