# EGS Entity-Relationship Model (`ER.md`)

Data model plan covering all 10 SRS modules (`SRS-01..SRS-120`).

```mermaid
erDiagram
    User ||--o| PlayerProfile : "has profile"
    User ||--o{ PasswordResetOTP : "requests reset"
    User ||--o{ Tournament : "organizes"
    User ||--o{ Notification : "receives"
    User ||--o{ DisputeReport : "submits / reviewed"

    PlayerProfile ||--o{ TeamMembership : "joins"
    PlayerProfile ||--o{ TeamInvitation : "invited"
    PlayerProfile ||--o{ TournamentRegistration : "solo entry"
    PlayerProfile ||--o{ PrizeAward : "wins solo"

    Team ||--o{ TeamMembership : "has roster"
    Team ||--o{ TeamInvitation : "sends invite"
    Team ||--o{ TournamentRegistration : "team entry"
    Team ||--o{ PrizeAward : "wins team"

    Tournament ||--o{ TournamentRegistration : "enrolls"
    Tournament ||--o{ Match : "contains"
    Tournament ||--o{ LeaderboardEntry : "ranks"
    Tournament ||--o{ StreamLink : "featured stream"
    Tournament ||--o{ PrizePoolRule : "defines split"
    Tournament ||--o{ PrizeAward : "awards"

    Match ||--o{ StreamLink : "embeds stream"
    Match }o--o| TournamentRegistration : "participant_a / participant_b / winner"
    Match }o--o| Match : "next_match / loser_next_match"

    User {
        bigint id PK
        string full_name
        string username UK
        string email UK
        string password
        string role "ADMIN|ORGANIZER|PLAYER|VIEWER"
        string contact_number
        string status "ACTIVE|BLOCKED"
        boolean onboarding_completed
        datetime created_at
    }

    PasswordResetOTP {
        bigint id PK
        bigint user_id FK
        string otp_code
        string reset_token UK
        datetime expires_at
        boolean is_used
        int attempts "wrong guesses; OTP burns at 5"
    }

    PlayerProfile {
        bigint id PK
        bigint user_id FK
        string player_code UK
        string in_game_name
        json preferred_games
        string contact_details
        int total_wins
        int total_losses
        int global_points
        int global_rank
        string status "ACTIVE|INACTIVE"
    }

    Team {
        bigint id PK
        string name
        string game
        string logo
        bigint captain_id FK
        string status "ACTIVE|DISBANDED"
        datetime created_at
    }

    TeamMembership {
        bigint id PK
        bigint team_id FK
        bigint player_id FK
        string member_role "CAPTAIN|MEMBER"
        datetime joined_at
    }

    TeamInvitation {
        bigint id PK
        bigint team_id FK
        bigint invited_player_id FK
        bigint invited_by_id FK
        string status "PENDING|ACCEPTED|DECLINED"
        datetime created_at
    }

    Tournament {
        bigint id PK
        string name UK
        string game
        string format "SINGLE_ELIMINATION|DOUBLE_ELIMINATION|ROUND_ROBIN"
        string participant_type "TEAM|SOLO"
        string seeding_mode "RANDOM|RANKED"
        int max_participants
        int max_team_size
        decimal prize_pool
        datetime start_date
        datetime end_date
        datetime registration_deadline
        string status "UPCOMING|ONGOING|COMPLETED|CANCELLED"
        bigint organizer_id FK
        text description
    }

    TournamentRegistration {
        bigint id PK
        bigint tournament_id FK
        bigint team_id FK
        bigint player_id FK
        int seed_number
        datetime registered_at
    }

    Match {
        bigint id PK
        bigint tournament_id FK
        string bracket_type "WINNERS|LOSERS|GRAND_FINAL|ROUND_ROBIN"
        int round_number
        int match_number
        bigint participant_a_id FK "TournamentRegistration"
        bigint participant_b_id FK "TournamentRegistration"
        bigint winner_id FK "TournamentRegistration"
        boolean slot_a_dead
        boolean slot_b_dead
        int next_slot
        int loser_next_slot
        int score_a
        int score_b
        boolean is_bye
        datetime scheduled_at
        int duration_minutes
        string status "UPCOMING|LIVE|COMPLETED|CANCELLED"
        bigint next_match_id FK
        bigint loser_next_match_id FK
        bigint submitted_by_id FK
        datetime result_submitted_at
    }

    LeaderboardEntry {
        bigint id PK
        bigint tournament_id FK
        bigint registration_id FK "TournamentRegistration"
        int wins
        int losses
        int score_diff
        int points
        int rank
        datetime updated_at
    }

    StreamLink {
        bigint id PK
        bigint tournament_id FK
        bigint match_id FK
        string platform "YOUTUBE|TWITCH|STREAMLABS"
        string url
        string channel_identifier
        string streamer_name
        boolean is_live
        int viewer_count
        datetime last_checked_at
    }

    PrizePoolRule {
        bigint id PK
        bigint tournament_id FK
        int placement
        decimal percentage
    }

    PrizeAward {
        bigint id PK
        bigint tournament_id FK
        int placement
        bigint registration_id FK "TournamentRegistration"
        decimal amount
        datetime awarded_at
    }

    Notification {
        bigint id PK
        bigint recipient_id FK
        string category "REGISTRATION|MATCH|TOURNAMENT|STREAM|TEAM|ADMIN"
        string title
        text message
        boolean is_read
        string delivery_status "PENDING|DELIVERED|FAILED"
        int retry_count
        json metadata
        datetime created_at
    }

    DisputeReport {
        bigint id PK
        bigint reporter_id FK
        bigint target_user_id FK
        bigint reviewed_by_id FK "nullable"
        bigint tournament_id FK
        bigint match_id FK
        string report_type "DISPUTE|ISSUE|FLAGGED_ACCOUNT"
        text description
        string status "OPEN|UNDER_REVIEW|RESOLVED|DISMISSED"
        text admin_notes
        datetime created_at
    }
```

## Constraints & Database Indexes (NFR 3.4 Performance)

### Integrity Constraints
- `TeamMembership`: `UNIQUE (team_id, player_id)` — prevents duplicate memberships on the same team.
- `TournamentRegistration`:
  - `UNIQUE (tournament_id, team_id)` (when `team_id IS NOT NULL`) — prevents duplicate team entries.
  - `UNIQUE (tournament_id, player_id)` (when `player_id IS NOT NULL`) — prevents duplicate solo entries.
  - `CHECK ((team_id IS NOT NULL AND player_id IS NULL) OR (team_id IS NULL AND player_id IS NOT NULL))` — ensures exactly one of `team` or `player` is set.

### Key Database Indexes

- `User`: unique indexes on `username`, `email`; composite/filter indexes on `role`, `status`.
- `PlayerProfile`: unique index on `player_code`; indexes on `global_rank`, `status`.
- `Team`: partial/functional unique index on `(lower(name), game)` where `status = 'ACTIVE'`; indexes on `game`, `status`.
- `Tournament`: unique index on `name`; indexes on `game`, `status`, `format`, `start_date`.
- `Match`: indexes on `(tournament_id, round_number)`, `status`, `scheduled_at`.
- `LeaderboardEntry`: indexes on `(tournament_id, rank)`, `(tournament_id, points)`.
- `Notification`: indexes on `(recipient_id, is_read, created_at)`.
