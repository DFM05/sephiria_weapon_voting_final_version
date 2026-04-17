from datetime import datetime
from pathlib import Path
import random
from collections import defaultdict

import pandas as pd
import streamlit as st
import bcrypt
from streamlit_local_storage import LocalStorage

from db import (
    init_db,
    save_submission,
    get_community_leaderboard,
    clear_all_votes,
    validate_username,
    validate_password,
    create_user,
    get_user_by_username,
    create_session,
    get_session,
    delete_session,
    get_user_by_id,
    save_user_vote,
    create_comment,
    get_comments,
    delete_comment,
    like_comment,
    unlike_comment,
    get_liked_comment_ids,
    COMMENT_MAX_LENGTH,
    MAX_REPLIES_PER_USER_PER_COMMENT,
    like_weapon,
    unlike_weapon,
    get_weapon_liked_ids,
    get_weapon_like_counts,
    get_weapon_comment_counts,
    create_weapon_comment,
    get_weapon_comments,
    get_weapon_comment_liked_ids,
    like_weapon_comment,
    unlike_weapon_comment,
    delete_weapon_comment,
    get_user_weapon_comment,
    WEAPON_COMMENT_MAX_LENGTH,
    WEAPON_COMMENTS_PER_PAGE,
)

st.set_page_config(page_title="Sephiria 武器投票", layout="wide")

TOTAL_VOTES = 50
MAX_APPEARANCES_PER_WEAPON = 5
IMAGE_DIR = Path("weapon_images")
LOCAL_VOTED_KEY = "sephiria_voted"
SESSION_COOKIE_KEY = "sephiria_session"
PAGE_PARAM = "page"
GENERAL_COMMENTS_PER_PAGE = 20

local_storage = LocalStorage()

weapons = [
    {"id": 1001, "name": "星光闪烁"},
    {"id": 1002, "name": "冰冷愤怒"},
    {"id": 1003, "name": "岩石剑"},
    {"id": 1004, "name": "灰烬飘扬"},
    {"id": 1005, "name": "无垠原野"},
    {"id": 1006, "name": "收紧的恐惧"},
    {"id": 1007, "name": "归来守护"},
    {"id": 1008, "name": "胡萝卜剑"},
    {"id": 1009, "name": "葱根剑"},
    {"id": 1010, "name": "闪光的细剑"},
    {"id": 1011, "name": "火焰凝视"},
    {"id": 1012, "name": "冰之呼吸"},
    {"id": 1013, "name": "雷电之翼的振动"},
    {"id": 1014, "name": "冰川之刃"},
    {"id": 1015, "name": "暴风雪的前奏"},
    {"id": 1016, "name": "弩炮剑"},
    {"id": 1017, "name": "超导体"},
    {"id": 1018, "name": "索利斯使命"},
    {"id": 1019, "name": "食火獬豸"},
    {"id": 2001, "name": "默杀"},
    {"id": 2002, "name": "爱的眼神"},
    {"id": 2003, "name": "短暂自责"},
    {"id": 2004, "name": "红蛇碎击"},
    {"id": 2005, "name": "索利斯灰烬"},
    {"id": 2006, "name": "荆棘棒"},
    {"id": 2007, "name": "顽皮的恶作剧"},
    {"id": 2008, "name": "吱嘎的脊椎"},
    {"id": 2009, "name": "万年寒霜巨剑"},
    {"id": 2010, "name": "冰柱剑"},
    {"id": 2011, "name": "驱魔的重剑"},
    {"id": 2012, "name": "深红漩涡"},
    {"id": 2013, "name": "裁判官"},
    {"id": 2014, "name": "电击大剑E3G"},
    {"id": 2015, "name": "电击大剑S3G"},
    {"id": 2016, "name": "幻术师的遗产"},
    {"id": 2017, "name": "太初形态"},
    {"id": 2018, "name": "拉扎里恩"},
    {"id": 3001, "name": "无光之刃"},
    {"id": 3002, "name": "绝对向往"},
    {"id": 3003, "name": "爬行的绝望"},
    {"id": 3004, "name": "艰难实验"},
    {"id": 3005, "name": "炙热之刃"},
    {"id": 3006, "name": "燃烧之牙"},
    {"id": 3007, "name": "笼罩的阴云"},
    {"id": 3008, "name": "雷电之怒"},
    {"id": 3009, "name": "福寿草"},
    {"id": 3010, "name": "黑幕"},
    {"id": 3011, "name": "无尽沉浸"},
    {"id": 3012, "name": "模仿之书"},
    {"id": 3013, "name": "学院魔法剑-解放"},
    {"id": 4001, "name": "重型弩：加速核心"},
    {"id": 4002, "name": "弩：双子"},
    {"id": 4003, "name": "重型弩：火药合成"},
    {"id": 4004, "name": "重型弩：爆炸装置"},
    {"id": 4005, "name": "重型弩：连发装置"},
    {"id": 4006, "name": "重型弩：配备制导模块"},
    {"id": 4007, "name": "迷你加农炮"},
    {"id": 4008, "name": "重型弩：标记稳定化"},
    {"id": 4009, "name": "重型弩：聚云者"},
    {"id": 4010, "name": "重型弩：速冻结晶"},
    {"id": 4011, "name": "重型弩：扩展装置"},
    {"id": 4012, "name": "卡里姆的形象"},
    {"id": 4013, "name": "紫甲蜂弩"},
    {"id": 4014, "name": "XRA-9"},
    {"id": 5001, "name": "名刀【村正】"},
    {"id": 5002, "name": "怪刀【毫羽】"},
    {"id": 5003, "name": "炽焰赫尔巴努斯"},
    {"id": 5004, "name": "海蒂"},
    {"id": 5005, "name": "索利斯叶克里"},
    {"id": 5006, "name": "剑斩刀：飞柳"},
    {"id": 5007, "name": "斩剑刀：破舞"},
    {"id": 5008, "name": "优衣的短匕首"},
    {"id": 5009, "name": "亚达玛的誓约"},
    {"id": 5010, "name": "图书馆幽灵封印研究会第2型"},
    {"id": 5011, "name": "永霜的沉默"},
    {"id": 5012, "name": "纳斯特朗的碎片"},
    {"id": 5013, "name": "电光一闪"},
    {"id": 5014, "name": "破甲刀"},
    {"id": 6001, "name": "大力棍"},
    {"id": 6002, "name": "精灵融合杖伊洛妮卡"},
    {"id": 6003, "name": "海之锚"},
    {"id": 6004, "name": "无环锡杖"},
    {"id": 6005, "name": "圣海碎片"},
    {"id": 6006, "name": "突击枪卢阿施蕾娅"},
    {"id": 6007, "name": "突击枪普阿尔斯卡"},
    {"id": 6008, "name": "皮亚奥拉议事槌"},
    {"id": 6009, "name": "索利斯·布拉卡"},
    {"id": 6010, "name": "巫女的预言"},
    {"id": 6011, "name": "马拉斯皮纳"},
    {"id": 6012, "name": "比杜卡"},
    {"id": 6013, "name": "内波拉克斯"},
]


# ─── Helpers ───────────────────────────────────────────────────────────────────

def get_weapon_name_map():
    return {weapon["id"]: weapon["name"] for weapon in weapons}


def safe_int(value, default=1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def get_query_page(key, default=1):
    return max(1, safe_int(st.query_params.get(key, default), default))


def set_page(page_name):
    st.query_params[PAGE_PARAM] = page_name


def get_weapon_image_path(weapon_id):
    image_path = IMAGE_DIR / f"{weapon_id}.png"
    if image_path.exists():
        return str(image_path)
    return None


def get_rank_icon(rank):
    if rank == 1:
        return "🥇"
    if rank == 2:
        return "🥈"
    if rank == 3:
        return "🥉"
    return f"#{rank}"


def get_reply_count_for_user(comment_id, user_id):
    from db import get_connection

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM comments WHERE user_id = ? AND reply_to = ?",
        (user_id, comment_id),
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count


# ─── Auth helpers ──────────────────────────────────────────────────────────────

def get_current_user():
    """Return (user_id, username, ...) if valid session found, else None."""
    session_id = local_storage.getItem(SESSION_COOKIE_KEY)
    if not session_id:
        session_id = st.session_state.get("_sephiria_session")
    if not session_id:
        return None

    session = get_session(session_id)
    if not session:
        local_storage.setItem(SESSION_COOKIE_KEY, None)
        st.session_state.pop("_sephiria_session", None)
        return None

    # 拿到有效 session 后，回写到 session_state，增强页面切换稳定性
    st.session_state["_sephiria_session"] = session_id

    user = get_user_by_id(session[1])
    if not user:
        return None
    return user


def register_user(username, password):
    errors = []
    if not validate_username(username):
        errors.append("用户名必须为 6-16 个字符，仅限字母、数字、下划线。")
    if not validate_password(password):
        errors.append("密码长度必须为 6-16 个字符。")
    if get_user_by_username(username):
        errors.append("该用户名已被注册。")

    if errors:
        return False, errors[0]

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    create_user(username, password_hash)
    return True, None


def login_user(username, password):
    user = get_user_by_username(username)
    if not user:
        return False, "用户名或密码错误。"

    if not bcrypt.checkpw(password.encode("utf-8"), user[2].encode("utf-8")):
        return False, "用户名或密码错误。"

    session_id = create_session(user[0])
    local_storage.setItem(SESSION_COOKIE_KEY, session_id)
    st.session_state["_sephiria_session"] = session_id
    return True, None


def logout_user():
    session_id = local_storage.getItem(SESSION_COOKIE_KEY)
    if not session_id:
        session_id = st.session_state.get("_sephiria_session")

    if session_id:
        delete_session(session_id)

    local_storage.setItem(SESSION_COOKIE_KEY, None)
    st.session_state.pop("_sephiria_session", None)


# ─── Voting state helpers ──────────────────────────────────────────────────────

def sync_local_voted_state():
    value = local_storage.getItem(LOCAL_VOTED_KEY)
    if "local_voted_flag" not in st.session_state:
        st.session_state.local_voted_flag = None

    if value is not None:
        st.session_state.local_voted_flag = value


def has_local_voted():
    return st.session_state.get("local_voted_flag") == "true"


def mark_local_voted():
    local_storage.setItem(LOCAL_VOTED_KEY, "true")
    st.session_state.local_voted_flag = "true"


def clear_local_voted():
    local_storage.setItem(LOCAL_VOTED_KEY, "false")
    st.session_state.local_voted_flag = "false"


def generate_schedule(weapons_list, total_votes=50, max_appearances=5):
    weapon_ids = [weapon["id"] for weapon in weapons_list]
    weapon_map = {weapon["id"]: weapon for weapon in weapons_list}

    if len(weapon_ids) > total_votes * 2:
        raise ValueError("武器数量太多，当前轮数内无法保证每把至少出现一次。")

    if total_votes * 2 > len(weapon_ids) * max_appearances:
        raise ValueError("当前最大出场限制过低，无法填满全部轮数。")

    appearances = defaultdict(int)
    used_pairs = set()
    schedule = []

    shuffled_ids = weapon_ids[:]
    random.shuffle(shuffled_ids)

    i = 0
    while i + 1 < len(shuffled_ids):
        a = shuffled_ids[i]
        b = shuffled_ids[i + 1]
        pair_key = tuple(sorted((a, b)))

        schedule.append((weapon_map[a], weapon_map[b]))
        used_pairs.add(pair_key)
        appearances[a] += 1
        appearances[b] += 1
        i += 2

    if i < len(shuffled_ids):
        leftover = shuffled_ids[i]
        candidates = [
            wid
            for wid in weapon_ids
            if wid != leftover
            and appearances[wid] < max_appearances
            and tuple(sorted((leftover, wid))) not in used_pairs
        ]

        if not candidates:
            raise ValueError("无法为最后一把武器找到合法对手。")

        min_app = min(appearances[wid] for wid in candidates)
        candidates = [wid for wid in candidates if appearances[wid] == min_app]
        opponent = random.choice(candidates)

        pair_key = tuple(sorted((leftover, opponent)))
        schedule.append((weapon_map[leftover], weapon_map[opponent]))
        used_pairs.add(pair_key)
        appearances[leftover] += 1
        appearances[opponent] += 1

    attempts = 0
    max_attempts = 30000

    while len(schedule) < total_votes and attempts < max_attempts:
        attempts += 1

        available = [wid for wid in weapon_ids if appearances[wid] < max_appearances]
        if len(available) < 2:
            break

        min_app = min(appearances[wid] for wid in available)
        pool_a = [wid for wid in available if appearances[wid] == min_app]
        a = random.choice(pool_a)

        candidates_b = [
            wid for wid in available if wid != a and tuple(sorted((a, wid))) not in used_pairs
        ]
        if not candidates_b:
            continue

        min_b_app = min(appearances[wid] for wid in candidates_b)
        pool_b = [wid for wid in candidates_b if appearances[wid] == min_b_app]
        b = random.choice(pool_b)

        pair_key = tuple(sorted((a, b)))
        schedule.append((weapon_map[a], weapon_map[b]))
        used_pairs.add(pair_key)
        appearances[a] += 1
        appearances[b] += 1

    if len(schedule) < total_votes:
        raise ValueError("在当前约束下无法生成完整赛程，请放宽限制。")

    return schedule


def ensure_vote_state_initialized():
    if "schedule" not in st.session_state:
        st.session_state.schedule = generate_schedule(
            weapons,
            total_votes=TOTAL_VOTES,
            max_appearances=MAX_APPEARANCES_PER_WEAPON,
        )

    if "current_round_index" not in st.session_state:
        st.session_state.current_round_index = 0

    if "vote_count" not in st.session_state:
        st.session_state.vote_count = 0

    if "results" not in st.session_state:
        st.session_state.results = {
            weapon["id"]: {
                "name": weapon["name"],
                "wins": 0,
                "appearances": 0,
            }
            for weapon in weapons
        }

    if "vote_history" not in st.session_state:
        st.session_state.vote_history = []

    if "submission_saved" not in st.session_state:
        st.session_state.submission_saved = False

    if "ranking_view" not in st.session_state:
        st.session_state.ranking_view = "styled"


def reset_vote_state():
    st.session_state.vote_count = 0
    st.session_state.current_round_index = 0
    st.session_state.schedule = generate_schedule(
        weapons,
        total_votes=TOTAL_VOTES,
        max_appearances=MAX_APPEARANCES_PER_WEAPON,
    )
    st.session_state.results = {
        weapon["id"]: {
            "name": weapon["name"],
            "wins": 0,
            "appearances": 0,
        }
        for weapon in weapons
    }
    st.session_state.vote_history = []
    st.session_state.submission_saved = False
    st.session_state.ranking_view = "styled"


def vote(winner_id, loser_id):
    if st.session_state.vote_count >= TOTAL_VOTES:
        return

    left_weapon, right_weapon = st.session_state.schedule[st.session_state.current_round_index]

    st.session_state.results[winner_id]["wins"] += 1
    st.session_state.results[winner_id]["appearances"] += 1
    st.session_state.results[loser_id]["appearances"] += 1

    st.session_state.vote_history.append(
        {
            "round_index": st.session_state.current_round_index + 1,
            "left_weapon_id": left_weapon["id"],
            "right_weapon_id": right_weapon["id"],
            "winner_weapon_id": winner_id,
            "loser_weapon_id": loser_id,
        }
    )

    st.session_state.vote_count += 1
    st.session_state.current_round_index += 1


def build_community_ranking_dataframe():
    rows = get_community_leaderboard()
    weapon_name_map = get_weapon_name_map()

    ranking_data = []
    for row in rows:
        weapon_id, wins, appearances, win_rate = row[0], row[1], row[2], row[3]
        likes = row[4] if len(row) > 4 else 0
        ranking_data.append(
            {
                "武器ID": weapon_id,
                "武器名称": weapon_name_map.get(weapon_id, f"未知武器 {weapon_id}"),
                "胜场": wins,
                "出场": appearances,
                "胜率": win_rate,
                "点赞": likes,
            }
        )

    if not ranking_data:
        return pd.DataFrame(columns=["武器ID", "武器名称", "胜场", "出场", "胜率", "点赞"])

    df = pd.DataFrame(ranking_data)
    df.index = df.index + 1
    return df


# ─── UI render helpers ─────────────────────────────────────────────────────────

def inject_custom_css():
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
            max-width: 1200px;
        }

        .hero-box {
            padding: 1.2rem 1.4rem;
            border-radius: 18px;
            background: linear-gradient(135deg, rgba(64,72,110,0.28), rgba(25,28,44,0.55));
            border: 1px solid rgba(255,255,255,0.10);
            margin-bottom: 1.2rem;
        }

        .hero-title {
            font-size: 2rem;
            font-weight: 800;
            margin-bottom: 0.25rem;
        }

        .hero-subtitle {
            font-size: 1rem;
            color: rgba(250,250,250,0.78);
            line-height: 1.6;
        }

        .progress-box {
            padding: 0.9rem 1rem;
            border-radius: 14px;
            background: rgba(255,255,255,0.04);
            border: 1px solid rgba(255,255,255,0.08);
            margin-bottom: 1rem;
            text-align: center;
        }

        .progress-text {
            font-size: 1.05rem;
            font-weight: 700;
        }

        .weapon-name {
            text-align: center;
            font-size: 1.25rem;
            font-weight: 800;
            margin-top: 0.35rem;
            margin-bottom: 0.65rem;
            min-height: 3rem;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .section-title {
            font-size: 1.4rem;
            font-weight: 800;
            margin-top: 0.3rem;
            margin-bottom: 0.75rem;
        }

        .finish-box {
            padding: 1rem 1.2rem;
            border-radius: 16px;
            background: linear-gradient(135deg, rgba(40,90,55,0.35), rgba(20,40,25,0.55));
            border: 1px solid rgba(120,255,160,0.18);
            margin-bottom: 1rem;
        }

        .warning-box {
            padding: 1rem 1.2rem;
            border-radius: 16px;
            background: linear-gradient(135deg, rgba(120,85,20,0.32), rgba(48,35,10,0.50));
            border: 1px solid rgba(255,210,100,0.20);
            margin-bottom: 1rem;
        }

        div[data-testid="stVerticalBlock"] div[data-testid="stButton"] > button {
            border-radius: 12px;
            font-weight: 700;
            min-height: 3rem;
        }

        div[data-testid="stImage"] img {
            display: block;
            margin-left: auto;
            margin-right: auto;
            image-rendering: pixelated;
        }

        .ranking-card {
            padding: 0.9rem 1rem;
            border-radius: 16px;
            background: rgba(255,255,255,0.035);
            border: 1px solid rgba(255,255,255,0.08);
            margin-bottom: 0.7rem;
        }

        .ranking-header {
            padding: 0.85rem 1rem;
            border-radius: 14px;
            background: rgba(255,255,255,0.05);
            border: 1px solid rgba(255,255,255,0.08);
            font-weight: 800;
            margin-bottom: 0.7rem;
        }

        .rank-badge {
            font-size: 1.4rem;
            font-weight: 800;
            text-align: center;
            margin-top: 0.7rem;
        }

        .rank-name {
            font-size: 1.08rem;
            font-weight: 800;
            margin-top: 0.55rem;
        }

        .rank-stat {
            font-size: 1rem;
            font-weight: 700;
            text-align: center;
            margin-top: 0.8rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero():
    st.markdown(
        """
        <div class="hero-box">
            <div class="hero-title">Sephiria 武器投票站</div>
            <div class="hero-subtitle">
                从随机出现的两把武器中选出你认为更强的一把。<br>
                共进行 50 轮投票，<strong>完成全部50轮后</strong>结果将计入社区总榜。
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_auth_header():
    user = get_current_user()
    col1, col2, col3 = st.columns([1, 1, 1])

    with col1:
        if user:
            st.markdown(f"**👤 {user[1]}**", unsafe_allow_html=True)

    with col2:
        if user:
            if st.button("注销", key="header_logout", use_container_width=True):
                logout_user()
                st.rerun()
        else:
            if st.button("登录", key="header_login", use_container_width=True):
                set_page("login")
                st.rerun()
            if st.button("注册", key="header_register", use_container_width=True):
                set_page("register")
                st.rerun()

    with col3:
        if st.button("💬 留言板", key="header_comments", use_container_width=True):
            set_page("comments")
            st.rerun()


def render_register_page():
    st.markdown("### 注册账户")
    username = st.text_input("用户名（6-16字符，字母数字下划线）", max_chars=16, key="reg_username")
    password = st.text_input("密码（6-16字符）", type="password", key="reg_password")
    password2 = st.text_input("确认密码", type="password", key="reg_password2")

    if st.button("注册", key="reg_submit", use_container_width=True):
        if password != password2:
            st.error("两次密码不一致。")
        else:
            ok, err = register_user(username, password)
            if ok:
                st.success("注册成功！请登录。")
                set_page("login")
                st.rerun()
            else:
                st.error(err)

    st.caption("已有账户？[登录](/?page=login)")
    if st.button("返回投票页", key="reg_back", use_container_width=True):
        set_page("home")
        st.rerun()


def render_login_page():
    st.markdown("### 登录账户")
    username = st.text_input("用户名", key="login_username")
    password = st.text_input("密码", type="password", key="login_password")

    if st.button("登录", key="login_submit", use_container_width=True):
        ok, err = login_user(username, password)
        if ok:
            set_page("home")
            st.rerun()
        else:
            st.error(err)

    st.caption("没有账户？[注册](/?page=register)")
    if st.button("返回投票页", key="login_back", use_container_width=True):
        set_page("home")
        st.rerun()


def render_weapon_card(weapon, opponent, button_key):
    with st.container(border=True):
        image_path = get_weapon_image_path(weapon["id"])

        if image_path:
            img_col1, img_col2, img_col3 = st.columns([1, 2, 1])
            with img_col2:
                st.image(image_path, width=220)
        else:
            st.write("暂无图片")

        st.markdown(
            f'<div class="weapon-name">{weapon["name"]}</div>',
            unsafe_allow_html=True,
        )

        if st.button(f"选择 {weapon['name']}", key=button_key, use_container_width=True):
            vote(weapon["id"], opponent["id"])
            st.rerun()


def render_ranking_row(rank, row, user, liked_ids, comment_counts):
    weapon_id = row["武器ID"]
    weapon_name = row["武器名称"]
    wins = int(row["胜场"])
    appearances = int(row["出场"])
    win_rate = row["胜率"]
    likes = int(row.get("点赞", 0))
    rank_icon = get_rank_icon(rank)
    image_path = get_weapon_image_path(weapon_id)
    is_liked = weapon_id in liked_ids
    comment_count = comment_counts.get(weapon_id, 0)

    st.markdown('<div class="ranking-card">', unsafe_allow_html=True)

    col_rank, col_img, col_name, col_stats, col_rate, col_comment = st.columns(
        [0.8, 1.0, 2.5, 1.5, 1.0, 1.0]
    )

    with col_rank:
        st.markdown(f'<div class="rank-badge">{rank_icon}</div>', unsafe_allow_html=True)

    with col_img:
        if image_path:
            st.image(image_path, width=72)

    with col_name:
        st.markdown(f'<div class="rank-name">{weapon_name}</div>', unsafe_allow_html=True)
        if user:
            liked_label = "❤️" if is_liked else "🤍"
            if st.button(f"{liked_label} {likes}", key=f"wl_{weapon_id}", use_container_width=True):
                if is_liked:
                    unlike_weapon(weapon_id, user[0])
                else:
                    ok, err = like_weapon(weapon_id, user[0])
                    if not ok:
                        st.error(err)
                st.rerun()
        else:
            st.caption(f"🤍 {likes}")

    with col_stats:
        st.markdown(f'<div class="rank-stat">{wins} / {appearances}</div>', unsafe_allow_html=True)
        st.caption("胜场 / 出场")

    with col_rate:
        st.markdown(f'<div class="rank-stat">{win_rate}%</div>', unsafe_allow_html=True)
        st.caption("胜率")

    with col_comment:
        if st.button(f"💬 {comment_count}", key=f"open_wc_{weapon_id}", use_container_width=True):
            st.query_params["page"] = "weapon_comments"
            st.query_params["id"] = str(weapon_id)
            st.rerun()
        st.caption("留言")

    st.markdown("</div>", unsafe_allow_html=True)


def render_ranking_board(df):
    st.markdown(
        """
        <div class="ranking-header">
            社区累计排行榜（美化版）
        </div>
        """,
        unsafe_allow_html=True,
    )

    if df.empty:
        st.info("当前还没有社区投票数据。")
        return

    user = get_current_user()
    liked_ids = get_weapon_liked_ids(user[0] if user else None)
    comment_counts = get_weapon_comment_counts()

    for rank, (_, row) in enumerate(df.iterrows(), start=1):
        render_ranking_row(rank, row, user, liked_ids, comment_counts)


def render_simple_ranking_table(df):
    if df.empty:
        st.info("当前还没有社区投票数据。")
        return

    display_df = df.copy().drop(columns=["武器ID"])
    st.dataframe(display_df, use_container_width=True, height=650)


def render_admin_tools():
    admin_code = st.secrets.get("admin_reset_code", "")

    with st.expander("管理员工具"):
        st.caption("仅供你自己测试、修复网站和管理数据时使用。")
        entered_code = st.text_input("管理员口令", type="password", key="admin_code_input")

        if st.button("清除本地已投票标记并重置当前浏览器", use_container_width=True):
            if admin_code and entered_code == admin_code:
                clear_local_voted()
                reset_vote_state()
                st.success("已清除本地标记并重置当前浏览器。")
                st.rerun()
            elif not admin_code:
                st.error("当前没有配置 admin_reset_code。")
            else:
                st.error("管理员口令不正确。")

        if st.button("清空全部社区投票数据", use_container_width=True):
            if admin_code and entered_code == admin_code:
                clear_all_votes()
                st.success("全部社区投票数据已清空。")
                st.rerun()
            elif not admin_code:
                st.error("当前没有配置 admin_reset_code。")
            else:
                st.error("管理员口令不正确。")


def render_ranking_section():
    top_col1, top_col2 = st.columns([1, 1])

    with top_col1:
        if st.session_state.ranking_view == "styled":
            if st.button("切换到精简版", use_container_width=True):
                st.session_state.ranking_view = "simple"
                st.rerun()
        else:
            if st.button("切换到美化版", use_container_width=True):
                st.session_state.ranking_view = "styled"
                st.rerun()

    with top_col2:
        render_admin_tools()

    st.markdown('<div class="section-title">社区累计排行榜</div>', unsafe_allow_html=True)

    df = build_community_ranking_dataframe()
    if st.session_state.ranking_view == "styled":
        render_ranking_board(df)
    else:
        render_simple_ranking_table(df)


# ─── Comment pages ─────────────────────────────────────────────────────────────

def render_weapon_comments_page():
    weapon_id = st.query_params.get("id")
    if not weapon_id:
        st.error("未指定武器。")
        return

    try:
        weapon_id = int(weapon_id)
    except (ValueError, TypeError):
        st.error("无效的武器ID。")
        return

    weapon_name = next((w["name"] for w in weapons if w["id"] == weapon_id), f"武器 {weapon_id}")
    user = get_current_user()

    st.markdown(f"### 💬 {weapon_name} 的留言")

    if st.button("← 返回排行榜", key="back_to_ranking", use_container_width=True):
        st.query_params.clear()
        st.query_params["page"] = "home"
        st.rerun()

    admin_code = st.secrets.get("admin_reset_code", "")
    is_admin = st.session_state.get("comments_admin_mode", False)

    admin_wants_on = st.checkbox("🛠 管理员模式", value=is_admin, key="admin_toggle_wc")
    if is_admin:
        if st.button("关闭管理员模式", key="close_admin_mode_wc"):
            st.session_state["comments_admin_mode"] = False
            st.rerun()
    elif admin_wants_on:
        entered = st.text_input("管理员口令", type="password", key="admin_comments_code_wc")
        if entered == admin_code:
            st.session_state["comments_admin_mode"] = True
            st.rerun()
        elif entered and entered != admin_code:
            st.error("口令不正确")

    if user:
        existing = get_user_weapon_comment(user[0], weapon_id)
        if existing:
            st.success("你的留言：")
            st.markdown(existing[1])
        else:
            content_key = f"wc_text_{weapon_id}"
            if content_key not in st.session_state:
                st.session_state[content_key] = ""

            content = st.text_area(
                f"留言内容（{WEAPON_COMMENT_MAX_LENGTH}字以内）",
                key=content_key,
                height=100,
            )
            st.caption(f"{len(content)} / {WEAPON_COMMENT_MAX_LENGTH}")

            if st.button("发布留言", key=f"wc_submit_{weapon_id}", use_container_width=True):
                if not content.strip():
                    st.error("留言内容不能为空。")
                elif len(content) > WEAPON_COMMENT_MAX_LENGTH:
                    st.error(f"留言不能超过{WEAPON_COMMENT_MAX_LENGTH}字。")
                else:
                    ok, err = create_weapon_comment(weapon_id, user[0], user[1], content.strip())
                    if ok:
                        st.rerun()
                    else:
                        st.error(err)
    else:
        st.info("登录后方可留言。")

    st.markdown("---")

    page = get_query_page(f"wcp_{weapon_id}", 1)
    comments, total = get_weapon_comments(weapon_id, page)
    total_pages = max(1, (total + WEAPON_COMMENTS_PER_PAGE - 1) // WEAPON_COMMENTS_PER_PAGE)
    liked_ids = get_weapon_comment_liked_ids(user[0] if user else None)

    if not comments:
        st.info("暂无留言，快来抢沙发吧！")
    else:
        for comment_id, comment_user_id, username, content, likes, created_at in comments:
            ts_str = datetime.fromisoformat(created_at).strftime("%Y-%m-%d %H:%M:%S")
            is_liked = comment_id in liked_ids
            can_delete = bool(user and (user[0] == comment_user_id or is_admin))

            with st.container(border=True):
                col_header, col_actions = st.columns([6, 2])

                with col_header:
                    st.markdown(f"**{username}** · {ts_str}")

                with col_actions:
                    if can_delete:
                        if st.button("🗑 删除", key=f"wcd_{comment_id}", use_container_width=True):
                            delete_weapon_comment(comment_id, user[0] if user else None, as_admin=is_admin)
                            st.rerun()

                st.markdown(content)

                if user:
                    liked_label = "💗" if is_liked else "🤍"
                    if st.button(f"{liked_label} {likes}", key=f"wcl_{comment_id}", use_container_width=True):
                        if is_liked:
                            unlike_weapon_comment(comment_id, user[0])
                        else:
                            like_weapon_comment(comment_id, user[0])
                        st.rerun()
                else:
                    st.caption(f"🤍 {likes}")

    if total_pages > 1:
        nav_col1, nav_col2, nav_col3 = st.columns([1, 1, 1])

        with nav_col1:
            if page > 1:
                if st.button("⬅ 上一页", key=f"wc_prev_{weapon_id}", use_container_width=True):
                    st.query_params[f"wcp_{weapon_id}"] = page - 1
                    st.rerun()

        with nav_col3:
            if page < total_pages:
                if st.button("下一页 ➡", key=f"wc_next_{weapon_id}", use_container_width=True):
                    st.query_params[f"wcp_{weapon_id}"] = page + 1
                    st.rerun()

        st.caption(f"第 {page} / {total_pages} 页，共 {total} 条")


def render_comments_page():
    user = get_current_user()
    admin_code = st.secrets.get("admin_reset_code", "")
    is_admin = st.session_state.get("comments_admin_mode", False)

    st.markdown("### 💬 留言板")

    admin_wants_on = st.checkbox("🛠 管理员模式", value=is_admin, key="admin_toggle")

    if is_admin:
        st.success("管理员模式已开启，可删除任意留言")
        if st.button("关闭管理员模式", key="close_admin_mode"):
            st.session_state["comments_admin_mode"] = False
            st.rerun()
    elif admin_wants_on:
        entered = st.text_input("管理员口令", type="password", key="admin_comments_code")
        if entered == admin_code:
            st.session_state["comments_admin_mode"] = True
            st.rerun()
        elif entered and entered != admin_code:
            st.error("口令不正确")

    if st.button("← 返回投票页", key="comments_back", use_container_width=True):
        set_page("home")
        st.rerun()

    if user:
        with st.form("comment_form", clear_on_submit=True):
            content = st.text_area(
                f"留言内容（{COMMENT_MAX_LENGTH}字以内）",
                key="comment_content",
                height=120,
            )
            left, right = st.columns([1, 1])
            with left:
                st.caption(f"{len(content)} / {COMMENT_MAX_LENGTH}")
            with right:
                submitted = st.form_submit_button("发布留言", use_container_width=True)

            if submitted:
                if not content.strip():
                    st.error("留言内容不能为空。")
                elif len(content) > COMMENT_MAX_LENGTH:
                    st.error(f"留言不能超过{COMMENT_MAX_LENGTH}字。")
                else:
                    ok, err = create_comment(user[0], user[1], content.strip())
                    if ok:
                        st.success("留言发布成功！")
                        st.rerun()
                    else:
                        st.error(err)
    else:
        st.info("登录后方可发表评论。")

    st.markdown("---")

    page = get_query_page("comment_page", 1)
    top_comments, replies_map, total = get_comments(page)
    total_pages = max(1, (total + GENERAL_COMMENTS_PER_PAGE - 1) // GENERAL_COMMENTS_PER_PAGE)
    liked_ids = get_liked_comment_ids(user[0] if user else None)

    if not top_comments:
        st.info("暂无留言，快来抢沙发吧！")
    else:
        for comment in top_comments:
            comment_id, comment_user_id, username, content, reply_to, likes, created_at = comment
            ts_str = datetime.fromisoformat(created_at).strftime("%Y-%m-%d %H:%M:%S")
            replies = replies_map.get(comment_id, [])
            is_liked = comment_id in liked_ids
            can_delete = bool(user and (user[0] == comment_user_id or is_admin))

            with st.container(border=True):
                col_header, col_actions = st.columns([6, 2])

                with col_header:
                    st.markdown(f"**{username}** · {ts_str}")

                with col_actions:
                    if can_delete:
                        if st.button("🗑", key=f"del_c_{comment_id}", use_container_width=True):
                            delete_comment(comment_id, user[0] if user else None, as_admin=is_admin)
                            st.rerun()

                st.markdown(content)

                action_cols = st.columns([1, 1, 4])

                with action_cols[0]:
                    if user:
                        liked_label = "💗" if is_liked else "🤍"
                        if st.button(f"{liked_label} {likes}", key=f"like_c_{comment_id}", use_container_width=True):
                            if is_liked:
                                unlike_comment(comment_id, user[0])
                            else:
                                like_comment(comment_id, user[0])
                            st.rerun()
                    else:
                        st.caption(f"🤍 {likes}")

                with action_cols[1]:
                    if user:
                        reply_count = get_reply_count_for_user(comment_id, user[0])
                        if reply_count < MAX_REPLIES_PER_USER_PER_COMMENT:
                            if st.button(f"💬 回复", key=f"reply_btn_{comment_id}", use_container_width=True):
                                st.session_state[f"reply_expanded_{comment_id}"] = (
                                    not st.session_state.get(f"reply_expanded_{comment_id}", False)
                                )
                        else:
                            st.caption("💬 已达上限")

                st.markdown("")

                if user and st.session_state.get(f"reply_expanded_{comment_id}", False):
                    with st.form(f"reply_form_{comment_id}", clear_on_submit=True):
                        reply_content = st.text_area(
                            f"回复内容（{COMMENT_MAX_LENGTH}字）",
                            key=f"reply_text_{comment_id}",
                            height=80,
                        )
                        r_left, r_right = st.columns([1, 1])

                        with r_left:
                            st.caption(f"{len(reply_content)} / {COMMENT_MAX_LENGTH}")

                        with r_right:
                            r_submitted = st.form_submit_button("发送回复", use_container_width=True)

                        if r_submitted:
                            if not reply_content.strip():
                                st.error("回复内容不能为空。")
                            elif len(reply_content) > COMMENT_MAX_LENGTH:
                                st.error(f"回复不能超过{COMMENT_MAX_LENGTH}字。")
                            else:
                                ok, err = create_comment(
                                    user[0],
                                    user[1],
                                    reply_content.strip(),
                                    reply_to=comment_id,
                                )
                                if ok:
                                    st.session_state[f"reply_expanded_{comment_id}"] = False
                                    st.rerun()
                                else:
                                    st.error(err)

                for reply in replies:
                    reply_id, reply_user_id, reply_username, reply_content, _, reply_likes, reply_created_at = reply
                    reply_ts_str = datetime.fromisoformat(reply_created_at).strftime("%Y-%m-%d %H:%M:%S")
                    reply_is_liked = reply_id in liked_ids
                    reply_can_delete = bool(user and (user[0] == reply_user_id or is_admin))

                    with st.container():
                        col_r_header, col_r_actions = st.columns([6, 2])

                        with col_r_header:
                            st.markdown(f"&nbsp;&nbsp;&nbsp;&nbsp;├ **{reply_username}** · {reply_ts_str}")

                        with col_r_actions:
                            if reply_can_delete:
                                if st.button("🗑", key=f"del_r_{reply_id}", use_container_width=True):
                                    delete_comment(reply_id, user[0] if user else None, as_admin=is_admin)
                                    st.rerun()

                        st.markdown(f"&nbsp;&nbsp;&nbsp;&nbsp;{reply_content}")

                        r_action_cols = st.columns([1, 1, 4])

                        with r_action_cols[0]:
                            if user:
                                r_liked_label = "💗" if reply_is_liked else "🤍"
                                if st.button(f"{r_liked_label} {reply_likes}", key=f"like_r_{reply_id}", use_container_width=True):
                                    if reply_is_liked:
                                        unlike_comment(reply_id, user[0])
                                    else:
                                        like_comment(reply_id, user[0])
                                    st.rerun()
                            else:
                                st.caption(f"🤍 {reply_likes}")

                        st.markdown("")

    if total_pages > 1:
        nav_col1, nav_col2, nav_col3 = st.columns([1, 1, 1])

        with nav_col1:
            if page > 1:
                if st.button("⬅ 上一页", key="prev_page", use_container_width=True):
                    st.query_params["comment_page"] = page - 1
                    st.rerun()

        with nav_col3:
            if page < total_pages:
                if st.button("下一页 ➡", key="next_page", use_container_width=True):
                    st.query_params["comment_page"] = page + 1
                    st.rerun()

        st.caption(f"第 {page} / {total_pages} 页，共 {total} 条留言")


# ─── Main app ──────────────────────────────────────────────────────────────────

init_db()
inject_custom_css()
render_hero()
sync_local_voted_state()

current_page = st.query_params.get(PAGE_PARAM, "home")
current_user = get_current_user()

if current_page == "register":
    render_auth_header()
    render_register_page()

elif current_page == "login":
    render_auth_header()
    render_login_page()

elif current_page == "comments":
    render_auth_header()
    render_comments_page()

elif current_page == "weapon_comments":
    render_auth_header()
    st.query_params[PAGE_PARAM] = "weapon_comments"
    render_weapon_comments_page()

else:
    render_auth_header()
    ensure_vote_state_initialized()

    is_finished = st.session_state.vote_count >= TOTAL_VOTES
    already_voted_locally = has_local_voted()

    if is_finished and not st.session_state.submission_saved:
        save_submission(st.session_state.vote_history)
        if current_user:
            save_user_vote(current_user[0], st.session_state.vote_history)
        st.session_state.submission_saved = True
        mark_local_voted()

    if already_voted_locally and not is_finished:
        st.markdown(
            """
            <div class="warning-box">
                <div class="section-title">你已经提交过投票</div>
                当前浏览器已记录为"已完成投票"，因此默认不能重复提交。
            </div>
            """,
            unsafe_allow_html=True,
        )
        render_ranking_section()

    elif not is_finished:
        left_weapon, right_weapon = st.session_state.schedule[st.session_state.current_round_index]

        st.markdown(
            f"""
            <div class="progress-box">
                <div class="progress-text">当前进度：{st.session_state.vote_count} / {TOTAL_VOTES} 轮</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        gap_col1, col1, mid_col, col2, gap_col2 = st.columns([0.2, 1, 0.15, 1, 0.2])

        with col1:
            render_weapon_card(left_weapon, right_weapon, "left_vote")

        with mid_col:
            st.markdown(
                "<div style='text-align:center; font-size:1.8rem; font-weight:800; margin-top:10rem;'>VS</div>",
                unsafe_allow_html=True,
            )

        with col2:
            render_weapon_card(right_weapon, left_weapon, "right_vote")

        st.write("")
        st.caption(
            f"赛程规则：50轮内同一对不会重复；每把武器至少出现1次；每把武器最多出现{MAX_APPEARANCES_PER_WEAPON}次。"
        )

        render_admin_tools()

    else:
        st.markdown(
            f"""
            <div class="finish-box">
                <div class="section-title">投票结束</div>
                你已经完成了 {TOTAL_VOTES} 轮投票，本次结果已计入社区总榜。
            </div>
            """,
            unsafe_allow_html=True,
        )
        render_ranking_section()