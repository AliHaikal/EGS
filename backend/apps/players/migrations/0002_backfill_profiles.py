from django.db import migrations


def create_missing_profiles(apps, schema_editor):
    """Give every existing PLAYER account a profile (SRS-52, SRS-53)."""
    User = apps.get_model("accounts", "User")
    PlayerProfile = apps.get_model("players", "PlayerProfile")
    for user in User.objects.filter(role="PLAYER").exclude(player_profile__isnull=False):
        profile = PlayerProfile.objects.create(
            user=user, in_game_name=user.username, contact_details=user.contact_number
        )
        profile.player_code = f"EGS-P-{profile.pk:05d}"
        profile.save(update_fields=["player_code"])


class Migration(migrations.Migration):
    dependencies = [("players", "0001_initial"), ("accounts", "0002_otp_attempts")]
    operations = [migrations.RunPython(create_missing_profiles, migrations.RunPython.noop)]
