import re
import secrets
import sqlite3
from datetime import datetime, timedelta

DB_PATH = "community_votes.db"

# Username: 6-16 chars, alphanumeric + underscore
USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_]{6,16}$")
# Password: 6-16 chars, any visible character
PASSWORD_MIN_LEN = 6
PASSWORD_MAX_LEN = 16

SESSION_EXPIRY_DAYS = 7


def get_connection():
    return sqlite3.connect(DB_PATH)

def clear_all_votes():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM votes")
    cursor.execute("DELETE FROM submissions")
    cursor.execute("DELETE FROM user_votes")
    cursor.execute("DELETE FROM comment_likes")
    cursor.execute("DELETE FROM comments")
    cursor.execute("DELETE FROM weapon_comment_likes")
    cursor.execute("DELETE FROM weapon_comments")
    cursor.execute("DELETE FROM weapon_likes")

    conn.commit()
    conn.close()

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submitted_at TEXT NOT NULL
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submission_id INTEGER NOT NULL,
            round_index INTEGER NOT NULL,
            left_weapon_id INTEGER NOT NULL,
            right_weapon_id INTEGER NOT NULL,
            winner_weapon_id INTEGER NOT NULL,
            loser_weapon_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (submission_id) REFERENCES submissions(id)
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS user_votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            round_index INTEGER NOT NULL,
            left_weapon_id INTEGER NOT NULL,
            right_weapon_id INTEGER NOT NULL,
            winner_weapon_id INTEGER NOT NULL,
            loser_weapon_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT NOT NULL,
            content TEXT NOT NULL,
            reply_to INTEGER,
            likes INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (reply_to) REFERENCES comments(id)
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS comment_likes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            comment_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(comment_id, user_id),
            FOREIGN KEY (comment_id) REFERENCES comments(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """
    )

    # Weapon likes
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS weapon_likes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            weapon_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(weapon_id, user_id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """
    )

    # Weapon comments
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS weapon_comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            weapon_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            content TEXT NOT NULL,
            likes INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            UNIQUE(weapon_id, user_id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """
    )

    # Weapon comment likes
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS weapon_comment_likes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            comment_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(comment_id, user_id),
            FOREIGN KEY (comment_id) REFERENCES weapon_comments(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """
    )

    # Migration: add reply_to and likes columns if missing (old schema)
    for col, dtype in [("reply_to", "INTEGER"), ("likes", "INTEGER DEFAULT 0")]:
        try:
            cursor.execute(f"ALTER TABLE comments ADD COLUMN {col} {dtype}")
        except Exception:
            pass

    conn.commit()
    conn.close()


def save_submission(vote_history):
    """
    vote_history: list[dict]
    每条格式示例：
    {
        "round_index": 1,
        "left_weapon_id": 1001,
        "right_weapon_id": 2004,
        "winner_weapon_id": 1001,
        "loser_weapon_id": 2004,
    }
    """
    conn = get_connection()
    cursor = conn.cursor()

    now = datetime.utcnow().isoformat()

    cursor.execute(
        "INSERT INTO submissions (submitted_at) VALUES (?)",
        (now,),
    )
    submission_id = cursor.lastrowid

    for row in vote_history:
        cursor.execute(
            """
            INSERT INTO votes (
                submission_id,
                round_index,
                left_weapon_id,
                right_weapon_id,
                winner_weapon_id,
                loser_weapon_id,
                created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                submission_id,
                row["round_index"],
                row["left_weapon_id"],
                row["right_weapon_id"],
                row["winner_weapon_id"],
                row["loser_weapon_id"],
                now,
            ),
        )

    conn.commit()
    conn.close()


def get_community_leaderboard():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        WITH appearances AS (
            SELECT left_weapon_id AS weapon_id FROM votes
            UNION ALL
            SELECT right_weapon_id AS weapon_id FROM votes
        ),
        appearance_counts AS (
            SELECT weapon_id, COUNT(*) AS appearances
            FROM appearances
            GROUP BY weapon_id
        ),
        win_counts AS (
            SELECT winner_weapon_id AS weapon_id, COUNT(*) AS wins
            FROM votes
            GROUP BY winner_weapon_id
        )
        SELECT
            a.weapon_id,
            COALESCE(w.wins, 0) AS wins,
            a.appearances,
            ROUND(
                COALESCE(w.wins, 0) * 100.0 / a.appearances,
                1
            ) AS win_rate,
            COALESCE(l.likes, 0) AS likes
        FROM appearance_counts a
        LEFT JOIN win_counts w
            ON a.weapon_id = w.weapon_id
        LEFT JOIN (
            SELECT weapon_id, COUNT(*) AS likes FROM weapon_likes GROUP BY weapon_id
        ) l
            ON a.weapon_id = l.weapon_id
        ORDER BY wins DESC, win_rate DESC, appearances DESC
        """
    )

    rows = cursor.fetchall()
    conn.close()

    return rows  # (weapon_id, wins, appearances, win_rate, likes)


# ─── User functions ────────────────────────────────────────────────────────────

def validate_username(username):
    return bool(USERNAME_PATTERN.match(username))


def validate_password(password):
    return PASSWORD_MIN_LEN <= len(password) <= PASSWORD_MAX_LEN


def create_user(username, password_hash):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat()
    cursor.execute(
        "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
        (username, password_hash, now),
    )
    conn.commit()
    conn.close()


def get_user_by_username(username):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, username, password_hash FROM users WHERE username = ?",
        (username,),
    )
    row = cursor.fetchone()
    conn.close()
    return row  # (id, username, password_hash) or None


def get_user_by_id(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row  # (id, username) or None


# ─── Session functions ─────────────────────────────────────────────────────────

def create_session(user_id):
    session_id = secrets.token_urlsafe(32)
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat()
    expires_at = (datetime.utcnow() + timedelta(days=SESSION_EXPIRY_DAYS)).isoformat()
    cursor.execute(
        "INSERT INTO sessions (session_id, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
        (session_id, user_id, now, expires_at),
    )
    conn.commit()
    conn.close()
    return session_id


def get_session(session_id):
    if not session_id:
        return None
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, user_id, expires_at FROM sessions WHERE session_id = ?",
        (session_id,),
    )
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return None
    expires_at = datetime.fromisoformat(row[2])
    if expires_at < datetime.utcnow():
        delete_session(session_id)
        return None
    return row  # (id, user_id, expires_at)


def delete_session(session_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()


# ─── User vote functions ───────────────────────────────────────────────────────

def save_user_vote(user_id, vote_history):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat()
    for row in vote_history:
        cursor.execute(
            """
            INSERT INTO user_votes (
                user_id, round_index, left_weapon_id, right_weapon_id,
                winner_weapon_id, loser_weapon_id, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                row["round_index"],
                row["left_weapon_id"],
                row["right_weapon_id"],
                row["winner_weapon_id"],
                row["loser_weapon_id"],
                now,
            ),
        )
    conn.commit()
    conn.close()


def clear_all_user_votes():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM user_votes")
    conn.commit()
    conn.close()


# ─── Comment functions ──────────────────────────────────────────────────────────

COMMENT_MAX_LENGTH = 2000
COMMENTS_PER_PAGE = 20
MAX_TOP_LEVEL_COMMENTS_PER_USER = 5
MAX_REPLIES_PER_USER_PER_COMMENT = 5


def _count_user_top_level_comments(conn, user_id):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM comments WHERE user_id = ? AND reply_to IS NULL",
        (user_id,),
    )
    return cursor.fetchone()[0]


def _count_user_replies_to(conn, user_id, reply_to):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM comments WHERE user_id = ? AND reply_to = ?",
        (user_id, reply_to),
    )
    return cursor.fetchone()[0]


def create_comment(user_id, username, content, reply_to=None):
    """reply_to=None means top-level comment; otherwise is the parent comment id."""
    if not content or len(content) > COMMENT_MAX_LENGTH:
        return False, "内容不能为空或超过限制。"
    conn = get_connection()
    cursor = conn.cursor()

    if reply_to is None:
        # Check top-level limit
        if _count_user_top_level_comments(conn, user_id) >= MAX_TOP_LEVEL_COMMENTS_PER_USER:
            conn.close()
            return False, f"一级留言最多发{MAX_TOP_LEVEL_COMMENTS_PER_USER}条。"
    else:
        # Check reply limit
        if _count_user_replies_to(conn, user_id, reply_to) >= MAX_REPLIES_PER_USER_PER_COMMENT:
            conn.close()
            return False, f"每条留言的回复最多{MAX_REPLIES_PER_USER_PER_COMMENT}条。"

    now = datetime.utcnow().isoformat()
    cursor.execute(
        "INSERT INTO comments (user_id, username, content, reply_to, likes, created_at) VALUES (?, ?, ?, ?, 0, ?)",
        (user_id, username, content, reply_to, now),
    )
    conn.commit()
    conn.close()
    return True, None


def get_comments(page=1, per_page=COMMENTS_PER_PAGE):
    conn = get_connection()
    cursor = conn.cursor()

    # Count top-level comments only
    cursor.execute("SELECT COUNT(*) FROM comments WHERE reply_to IS NULL")
    total = cursor.fetchone()[0]

    offset = (page - 1) * per_page
    cursor.execute(
        """
        SELECT id, user_id, username, content, reply_to, likes, created_at
        FROM comments
        WHERE reply_to IS NULL
        ORDER BY created_at DESC
        LIMIT ? OFFSET ?
        """,
        (per_page, offset),
    )
    top_rows = cursor.fetchall()

    # Fetch all replies for these top-level comments
    if top_rows:
        top_ids = [r[0] for r in top_rows]
        placeholders = ",".join("?" * len(top_ids))
        cursor.execute(
            f"""
            SELECT id, user_id, username, content, reply_to, likes, created_at
            FROM comments
            WHERE reply_to IN ({placeholders})
            ORDER BY created_at ASC
            """,
            top_ids,
        )
        reply_rows = cursor.fetchall()
    else:
        reply_rows = []

    conn.close()

    # Group replies by parent
    replies_map = {}
    for r in reply_rows:
        parent_id = r[5]  # reply_to is index 5
        if parent_id not in replies_map:
            replies_map[parent_id] = []
        replies_map[parent_id].append(r)

    return top_rows, replies_map, total


def get_liked_comment_ids(user_id):
    if user_id is None:
        return set()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT comment_id FROM comment_likes WHERE user_id = ?", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return {r[0] for r in rows}


def like_comment(comment_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat()
    try:
        cursor.execute(
            "INSERT INTO comment_likes (comment_id, user_id, created_at) VALUES (?, ?, ?)",
            (comment_id, user_id, now),
        )
        cursor.execute(
            "UPDATE comments SET likes = likes + 1 WHERE id = ?",
            (comment_id,),
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        # Already liked
        conn.close()
        return False


def unlike_comment(comment_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM comment_likes WHERE comment_id = ? AND user_id = ?",
        (comment_id, user_id),
    )
    affected = cursor.rowcount
    if affected > 0:
        cursor.execute(
            "UPDATE comments SET likes = MAX(0, likes - 1) WHERE id = ?",
            (comment_id,),
        )
    conn.commit()
    conn.close()
    return affected > 0


def delete_comment(comment_id, user_id, as_admin=False):
    """Delete comment/reply. as_admin bypasses user_id check. Also deletes all child replies and their likes."""
    conn = get_connection()
    cursor = conn.cursor()

    if not as_admin:
        cursor.execute("SELECT user_id FROM comments WHERE id = ?", (comment_id,))
        row = cursor.fetchone()
        if not row or row[0] != user_id:
            conn.close()
            return False

    # Delete likes on this comment
    cursor.execute("DELETE FROM comment_likes WHERE comment_id = ?", (comment_id,))
    # Delete child replies and their likes
    cursor.execute("SELECT id FROM comments WHERE reply_to = ?", (comment_id,))
    child_ids = [r[0] for r in cursor.fetchall()]
    for child_id in child_ids:
        cursor.execute("DELETE FROM comment_likes WHERE comment_id = ?", (child_id,))
        cursor.execute("DELETE FROM comments WHERE id = ?", (child_id,))
    # Delete the comment itself
    cursor.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
    conn.commit()
    conn.close()
    return True


# ─── Weapon like/comment functions ──────────────────────────────────────────────

WEAPON_COMMENT_MAX_LENGTH = 2000
WEAPON_COMMENTS_PER_PAGE = 10


def like_weapon(weapon_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat()
    try:
        cursor.execute(
            "INSERT INTO weapon_likes (weapon_id, user_id, created_at) VALUES (?, ?, ?)",
            (weapon_id, user_id, now),
        )
        conn.commit()
        conn.close()
        return True, None
    except sqlite3.IntegrityError:
        conn.close()
        return False, "你已经给这把武器点过赞了。"


def unlike_weapon(weapon_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM weapon_likes WHERE weapon_id = ? AND user_id = ?",
        (weapon_id, user_id),
    )
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


def get_weapon_liked_ids(user_id):
    if user_id is None:
        return set()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT weapon_id FROM weapon_likes WHERE user_id = ?", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return {r[0] for r in rows}


def get_weapon_like_counts():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT weapon_id, COUNT(*) FROM weapon_likes GROUP BY weapon_id")
    rows = cursor.fetchall()
    conn.close()
    return {r[0]: r[1] for r in rows}


def get_weapon_comment_counts():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT weapon_id, COUNT(*) FROM weapon_comments GROUP BY weapon_id")
    rows = cursor.fetchall()
    conn.close()
    return {r[0]: r[1] for r in rows}


def create_weapon_comment(weapon_id, user_id, username, content):
    if not content or len(content) > WEAPON_COMMENT_MAX_LENGTH:
        return False, "内容不能为空或超过限制。"
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat()
    try:
        cursor.execute(
            "INSERT INTO weapon_comments (weapon_id, user_id, username, content, likes, created_at) VALUES (?, ?, ?, ?, 0, ?)",
            (weapon_id, user_id, username, content, now),
        )
        conn.commit()
        conn.close()
        return True, None
    except sqlite3.IntegrityError:
        conn.close()
        return False, "你已经给这把武器留过言了。"


def get_weapon_comments(weapon_id, page=1, per_page=WEAPON_COMMENTS_PER_PAGE):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM weapon_comments WHERE weapon_id = ?",
        (weapon_id,),
    )
    total = cursor.fetchone()[0]

    offset = (page - 1) * per_page
    cursor.execute(
        """
        SELECT id, user_id, username, content, likes, created_at
        FROM weapon_comments
        WHERE weapon_id = ?
        ORDER BY created_at DESC
        LIMIT ? OFFSET ?
        """,
        (weapon_id, per_page, offset),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows, total


def get_weapon_comment_liked_ids(user_id):
    if user_id is None:
        return set()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT comment_id FROM weapon_comment_likes WHERE user_id = ?", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return {r[0] for r in rows}


def like_weapon_comment(comment_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat()
    try:
        cursor.execute(
            "INSERT INTO weapon_comment_likes (comment_id, user_id, created_at) VALUES (?, ?, ?)",
            (comment_id, user_id, now),
        )
        cursor.execute(
            "UPDATE weapon_comments SET likes = likes + 1 WHERE id = ?",
            (comment_id,),
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False


def unlike_weapon_comment(comment_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM weapon_comment_likes WHERE comment_id = ? AND user_id = ?",
        (comment_id, user_id),
    )
    affected = cursor.rowcount
    if affected > 0:
        cursor.execute(
            "UPDATE weapon_comments SET likes = MAX(0, likes - 1) WHERE id = ?",
            (comment_id,),
        )
    conn.commit()
    conn.close()
    return affected > 0


def delete_weapon_comment(comment_id, user_id, as_admin=False):
    conn = get_connection()
    cursor = conn.cursor()
    if not as_admin:
        cursor.execute("SELECT user_id FROM weapon_comments WHERE id = ?", (comment_id,))
        row = cursor.fetchone()
        if not row or row[0] != user_id:
            conn.close()
            return False
    cursor.execute("DELETE FROM weapon_comment_likes WHERE comment_id = ?", (comment_id,))
    cursor.execute("DELETE FROM weapon_comments WHERE id = ?", (comment_id,))
    conn.commit()
    conn.close()
    return True


def get_user_weapon_comment(user_id, weapon_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, content FROM weapon_comments WHERE user_id = ? AND weapon_id = ?",
        (user_id, weapon_id),
    )
    row = cursor.fetchone()
    conn.close()
    return row  # (id, content) or None