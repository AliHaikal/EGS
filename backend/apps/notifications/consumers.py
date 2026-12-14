from channels.generic.websocket import AsyncJsonWebsocketConsumer


class NotificationConsumer(AsyncJsonWebsocketConsumer):
    """Per-user stream: `{"type": "notification", "payload": {...}}` (SRS-113)."""

    async def connect(self):
        user = self.scope.get("user")
        if user is None or not user.is_authenticated:
            await self.close(code=4401)
            return
        self.group = f"user_{user.pk}"
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def notify(self, event):
        await self.send_json({"type": "notification", "payload": event["payload"]})


class TournamentConsumer(AsyncJsonWebsocketConsumer):
    """Public per-tournament stream: tells the page what to refetch (SRS-88, SRS-100, SRS-101)."""

    async def connect(self):
        self.group = f"tournament_{self.scope['url_route']['kwargs']['tournament_id']}"
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def tournament_event(self, event):
        await self.send_json({"type": event["event"], "tournament": event["tournament"],
                              "scope": event["scope"], "data": event["data"]})
