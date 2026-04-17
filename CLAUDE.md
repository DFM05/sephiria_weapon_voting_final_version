# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Streamlit-based weapon voting application for the game "Sephiria". Users vote on which weapon they think is stronger in a series of head-to-head matchups, and the community leaderboard aggregates all votes across users.

## Commands

```bash
# Run the app
streamlit run voting.py

# Install dependencies
uv sync
```

## Architecture

### Core Files

- **`voting.py`** — Main Streamlit app. Handles the UI, voting logic, schedule generation, leaderboard rendering, and user authentication (register/login/logout).

- **`db.py`** — SQLite database layer. Manages six tables:
  - `submissions` — records each voting session (anonymous users)
  - `votes` — individual matchup results within a session
  - `users` — registered users (username + bcrypt password hash)
  - `sessions` — active login sessions (session_id -> user_id, 7-day expiry)
  - `user_votes` — login users' vote history (internal tracking)
  - `comments` — user comments (user_id nullable for anonymous, username stored as snapshot)

### Key Logic in `voting.py`

- `generate_schedule()` — Creates the voting schedule with constraints: no duplicate pairs, each weapon appears at least once, no weapon appears more than `MAX_APPEARANCES_PER_WEAPON` (5) times in 50 rounds
- `vote()` — Records a single vote, updates session state, advances to next round
- `save_submission()` — Persists the completed voting session to the database
- `get_community_leaderboard()` — Queries the DB to compute wins, appearances, and win rate per weapon across all users

### Session State

Streamlit session state tracks: `vote_count`, `current_round_index`, `schedule`, `results`, `vote_history`, `submission_saved`, `ranking_view`.

### Local Storage

Uses `streamlit-local-storage` for two purposes: marking browsers that have already voted (`sephiria_voted`) and storing the session cookie (`sephiria_session`).

### Authentication

- Page routing via `st.query_params` (e.g., `?page=login`, `?page=register`, `?page=comments`, `?page=home`)
- Session ID stored in localStorage, validated server-side against `sessions` table on each request
- Passwords hashed with bcrypt via `passlib`
- Username: 6-16 chars, alphanumeric + underscore (validated with regex)
- Password: 6-16 chars (no complexity requirement)
- Session expires after 7 days

### Database

SQLite at `community_votes.db` (gitignored). The leaderboard query joins votes to compute per-weapon statistics using CTEs.

## Secrets

Streamlit secrets are stored in `.streamlit/secrets.toml`. The `admin_reset_code` key enables admin functionality to clear local storage or wipe all community votes.
