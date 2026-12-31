import json
import os
import secrets
import sqlite3
import string
import time
from datetime import datetime, timedelta, timezone
from flask import Flask, Response, jsonify, make_response, render_template, request
from werkzeug.security import check_password_hash, generate_password_hash

try:
    from pywebpush import webpush
except ImportError:
    webpush = None

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", secrets.token_hex(16))

DB_PATH = os.environ.get("DB_PATH", "chatroom.db")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "").strip().lower()
VAPID_PUBLIC_KEY = os.environ.get("VAPID_PUBLIC_KEY", "").strip()
VAPID_EMAIL = os.environ.get("VAPID_EMAIL", "mailto:admin@example.com").strip()


def normalize_vapid_private_key():
    raw = os.environ.get("VAPID_PRIVATE_KEY", "").strip()
    if not raw:
        return ""
    if "\\n" in raw:
        raw = raw.replace("\\n", "\n")
    if "BEGIN PRIVATE KEY" in raw and "\n" not in raw:
        body = raw.replace("-----BEGIN PRIVATE KEY-----", "").replace("-----END PRIVATE KEY-----", "").strip()
        lines = [body[i : i + 64] for i in range(0, len(body), 64)]
        raw = "-----BEGIN PRIVATE KEY-----\n" + "\n".join(lines) + "\n-----END PRIVATE KEY-----"
    return raw


VAPID_PRIVATE_KEY = normalize_vapid_private_key()

TW_TZ = timezone(timedelta(hours=8))
AVATAR_CHOICES = ["🦊", "🐼", "⚡", "🌙", "🎧", "🔥", "🍀", "🛸"]
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def now_tw_str():
    return datetime.now(TW_TZ).strftime("%H:%M")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                display_name TEXT NOT NULL,
                invite_code TEXT UNIQUE NOT NULL,
                avatar_emoji TEXT NOT NULL DEFAULT '🦊',
                last_seen REAL NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS friendships (
                user_id INTEGER NOT NULL,
                friend_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (user_id, friend_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (friend_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER NOT NULL,
                receiver_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                time_str TEXT NOT NULL,
                created_at REAL NOT NULL,
                FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at REAL NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS push_subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                endpoint TEXT UNIQUE NOT NULL,
                p256dh TEXT NOT NULL,
                auth TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )


def generate_invite_code(conn):
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(5))
        if not conn.execute("SELECT 1 FROM users WHERE invite_code = ?", (code,)).fetchone():
            return code


def is_admin_username(username):
    return bool(ADMIN_USERNAME) and (username or "").lower() == ADMIN_USERNAME


def get_current_user(conn):
    token = request.cookies.get("session_token") or request.headers.get("X-Session-Token", "")
    if not token:
        return None
    row = conn.execute(
        """
        SELECT u.id, u.username, u.display_name, u.invite_code, u.avatar_emoji
        FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ?
        """,
        (token,),
    ).fetchone()
    if not row:
        return None
    now_ts = time.time()
    conn.execute("UPDATE users SET last_seen = ? WHERE id = ?", (now_ts, row["id"]))
    user = dict(row)
    user["is_admin"] = is_admin_username(user["username"])
    return user


def set_session_cookie(resp, token):
    resp.set_cookie("session_token", token, httponly=True, samesite="Lax", max_age=86400 * 7)
    return resp


def send_push_to_user(conn, user_id, title, body):
    if not (webpush and VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY):
        return
    rows = conn.execute(
        "SELECT id, endpoint, p256dh, auth FROM push_subscriptions WHERE user_id = ?",
        (user_id,),
    ).fetchall()
    payload = json.dumps({"title": title, "body": body})
    for r in rows:
        try:
            webpush(
                subscription_info={
                    "endpoint": r["endpoint"],
                    "keys": {"p256dh": r["p256dh"], "auth": r["auth"]},
                },
                data=payload,
                vapid_private_key=VAPID_PRIVATE_KEY,
                vapid_claims={"sub": VAPID_EMAIL},
            )
        except Exception:
            conn.execute("DELETE FROM push_subscriptions WHERE id = ?", (r["id"],))


init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.get("/manifest.json")
def manifest():
    return jsonify({
        "name": "Link",
        "short_name": "Link",
        "description": "用 5 碼邀請碼，連上重要的人。",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0b0d12",
        "theme_color": "#0b0d12",
        "icons": [
            {"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any maskable"}
        ],
    })


@app.get("/icon.svg")
def app_icon():
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
        '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#3b82f6"/>'
        '<stop offset="50%" stop-color="#6366f1"/>'
        '<stop offset="100%" stop-color="#ec4899"/>'
        '</linearGradient></defs>'
        '<rect width="512" height="512" rx="120" fill="url(#g)"/>'
        '<text x="50%" y="54%" dominant-baseline="middle" text-anchor="middle" '
        'font-size="250" font-family="system-ui,sans-serif" font-weight="900" fill="#fff">L</text>'
        '</svg>'
    )
    return Response(svg, mimetype="image/svg+xml")


@app.get("/sw.js")
def service_worker():
    js = """
self.addEventListener('push', event => {
  const data = event.data ? event.data.json() : { title: 'Link', body: '有新訊息' };
  event.waitUntil(
    self.registration.showNotification(data.title || 'Link', {
      body: data.body || '',
      icon: '/icon.svg',
      badge: '/icon.svg',
      tag: 'link-msg',
      renotify: true
    })
  );
});
self.addEventListener('notificationclick', event => {
  event.notification.close();
  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true }).then(list => {
      for (const c of list) {
        if (c.url.includes(self.location.origin) && 'focus' in c) return c.focus();
      }
      if (clients.openWindow) return clients.openWindow('/');
    })
  );
});
"""
    return Response(js, mimetype="application/javascript")


@app.get("/api/push/key")
def api_push_key():
    return jsonify({"publicKey": VAPID_PUBLIC_KEY})


@app.post("/api/push/subscribe")
def api_push_subscribe():
    with get_db() as conn:
        me = get_current_user(conn)
        if not me:
            return jsonify({"error": "未登入"}), 401
        sub = request.get_json(silent=True) or {}
        endpoint = sub.get("endpoint")
        keys = sub.get("keys") or {}
        p256dh = keys.get("p256dh")
        auth = keys.get("auth")
        if not (endpoint and p256dh and auth):
            return jsonify({"error": "訂閱資料不完整"}), 400
        conn.execute(
            """
            INSERT INTO push_subscriptions (user_id, endpoint, p256dh, auth)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(endpoint) DO UPDATE SET user_id=excluded.user_id, p256dh=excluded.p256dh, auth=excluded.auth
            """,
            (me["id"], endpoint, p256dh, auth),
        )
        return jsonify({"ok": True})


@app.get("/api/me")
def api_me():
    with get_db() as conn:
        return jsonify({"user": get_current_user(conn)})


@app.post("/api/auth/register")
def api_register():
    body = request.get_json(silent=True) or {}
    username = str(body.get("username", "")).strip().lower()
    password = str(body.get("password", ""))
    display_name = (str(body.get("display_name", "")).strip() or username)[:20]
    allowed = set(string.ascii_lowercase + string.digits + "_")
    if not (3 <= len(username) <= 20) or not set(username).issubset(allowed):
        return jsonify({"error": "帳號需為 3~20 碼英數或底線"}), 400
    if len(password) < 4:
        return jsonify({"error": "密碼至少 4 碼"}), 400
    with get_db() as conn:
        if conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
            return jsonify({"error": "帳號已被使用"}), 409
        code = generate_invite_code(conn)
        now_ts = time.time()
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, display_name, invite_code, avatar_emoji, last_seen, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (username, generate_password_hash(password), display_name, code, "🦊", now_ts, datetime.now(TW_TZ).isoformat()),
        )
        token = secrets.token_urlsafe(24)
        conn.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, cur.lastrowid, now_ts))
        user = dict(conn.execute("SELECT id, username, display_name, invite_code, avatar_emoji FROM users WHERE id = ?", (cur.lastrowid,)).fetchone())
        user["is_admin"] = is_admin_username(user["username"])
    return set_session_cookie(make_response(jsonify({"user": user})), token)


@app.post("/api/auth/login")
def api_login():
    body = request.get_json(silent=True) or {}
    username = str(body.get("username", "")).strip().lower()
    password = str(body.get("password", ""))
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if not row or not check_password_hash(row["password_hash"], password):
            return jsonify({"error": "帳號或密碼錯誤"}), 401
        now_ts = time.time()
        conn.execute("UPDATE users SET last_seen = ? WHERE id = ?", (now_ts, row["id"]))
        token = secrets.token_urlsafe(24)
        conn.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, row["id"], now_ts))
        user = {k: row[k] for k in ("id", "username", "display_name", "invite_code", "avatar_emoji")}
        user["is_admin"] = is_admin_username(user["username"])
    return set_session_cookie(make_response(jsonify({"user": user})), token)


@app.post("/api/auth/logout")
def api_logout():
    token = request.cookies.get("session_token", "")
    if token:
        with get_db() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    resp = make_response(jsonify({"ok": True}))
    resp.delete_cookie("session_token")
    return resp


@app.route("/api/profile", methods=["PUT", "POST"])
def api_profile():
    with get_db() as conn:
        me = get_current_user(conn)
        if not me:
            return jsonify({"error": "未登入"}), 401
        body = request.get_json(silent=True) or {}
        display_name = str(body.get("display_name", me["display_name"])).strip()[:20]
        avatar_emoji = str(body.get("avatar_emoji", me["avatar_emoji"]))
        if not display_name:
            return jsonify({"error": "名稱不能為空"}), 400
        if avatar_emoji not in AVATAR_CHOICES:
            avatar_emoji = "🦊"
        conn.execute("UPDATE users SET display_name = ?, avatar_emoji = ? WHERE id = ?", (display_name, avatar_emoji, me["id"]))
        user = dict(conn.execute("SELECT id, username, display_name, invite_code, avatar_emoji FROM users WHERE id = ?", (me["id"],)).fetchone())
        user["is_admin"] = is_admin_username(user["username"])
        return jsonify({"user": user})


@app.get("/api/friends")
def api_friends():
    with get_db() as conn:
        me = get_current_user(conn)
        if not me:
            return jsonify({"error": "未登入"}), 401
        rows = conn.execute(
            """
            SELECT u.id, u.username, u.display_name, u.invite_code, u.avatar_emoji
            FROM friendships f JOIN users u ON u.id = f.friend_id
            WHERE f.user_id = ? ORDER BY u.display_name ASC
            """,
            (me["id"],),
        ).fetchall()
        return jsonify({"friends": [dict(r) for r in rows]})


@app.post("/api/friends/add")
def api_add_friend():
    code = str((request.get_json(silent=True) or {}).get("invite_code", "")).strip().upper()
    if len(code) != 5:
        return jsonify({"error": "請輸入 5 碼邀請碼"}), 400
    with get_db() as conn:
        me = get_current_user(conn)
        if not me:
            return jsonify({"error": "未登入"}), 401
        target = conn.execute("SELECT id, username, display_name, invite_code, avatar_emoji FROM users WHERE invite_code = ?", (code,)).fetchone()
        if not target:
            return jsonify({"error": "找不到這個邀請碼"}), 404
        if target["id"] == me["id"]:
            return jsonify({"error": "不能加自己為好友"}), 400
        now_iso = datetime.now(TW_TZ).isoformat()
        conn.execute("INSERT OR IGNORE INTO friendships (user_id, friend_id, created_at) VALUES (?, ?, ?)", (me["id"], target["id"], now_iso))
        conn.execute("INSERT OR IGNORE INTO friendships (user_id, friend_id, created_at) VALUES (?, ?, ?)", (target["id"], me["id"], now_iso))
        send_push_to_user(conn, target["id"], "Link 新好友", f"{me['display_name']} 加你為好友了！")
        return jsonify({"friend": dict(target)})


@app.route("/api/messages", methods=["GET", "POST"])
def api_messages():
    with get_db() as conn:
        me = get_current_user(conn)
        if not me:
            return jsonify({"error": "未登入"}), 401
        if request.method == "POST":
            body = request.get_json(silent=True) or {}
            receiver_id = int(body.get("receiver_id") or 0)
            text = str(body.get("text", "")).strip()[:200]
            if not text:
                return jsonify({"error": "訊息不能為空"}), 400
            if not conn.execute("SELECT 1 FROM friendships WHERE user_id = ? AND friend_id = ?", (me["id"], receiver_id)).fetchone():
                return jsonify({"error": "只能傳訊息給好友"}), 403
            conn.execute(
                "INSERT INTO messages (sender_id, receiver_id, text, time_str, created_at) VALUES (?, ?, ?, ?, ?)",
                (me["id"], receiver_id, text, now_tw_str(), time.time()),
            )
            send_push_to_user(conn, receiver_id, f"{me['avatar_emoji']} {me['display_name']}", text)
            return jsonify({"ok": True})
        peer_id = int(request.args.get("peer_id") or 0)
        rows = conn.execute(
            """
            SELECT m.id, m.sender_id, m.receiver_id, m.text, m.time_str,
                   u.display_name AS sender_name, u.avatar_emoji AS sender_avatar
            FROM messages m JOIN users u ON u.id = m.sender_id
            WHERE (m.sender_id = ? AND m.receiver_id = ?) OR (m.sender_id = ? AND m.receiver_id = ?)
            ORDER BY m.id ASC LIMIT 100
            """,
            (me["id"], peer_id, peer_id, me["id"]),
        ).fetchall()
        return jsonify({"messages": [dict(r) for r in rows]})


@app.get("/api/admin/overview")
def api_admin_overview():
    with get_db() as conn:
        me = get_current_user(conn)
        if not me:
            return jsonify({"error": "未登入"}), 401
        if not me["is_admin"]:
            return jsonify({"error": "需要管理員權限"}), 403
        users = [dict(r) for r in conn.execute("SELECT id, username, display_name, invite_code, avatar_emoji FROM users ORDER BY id DESC").fetchall()]
        msgs = [
            dict(r)
            for r in conn.execute(
                """
                SELECT m.id, m.text, m.time_str, u.display_name AS sender_name
                FROM messages m LEFT JOIN users u ON u.id = m.sender_id
                ORDER BY m.id DESC LIMIT 40
                """
            ).fetchall()
        ]
        return jsonify({"users": users, "messages": msgs})


@app.delete("/api/admin/users/<int:user_id>")
def api_admin_delete_user(user_id):
    with get_db() as conn:
        me = get_current_user(conn)
        if not me:
            return jsonify({"error": "未登入"}), 401
        if not me["is_admin"]:
            return jsonify({"error": "需要管理員權限"}), 403
        if user_id == me["id"]:
            return jsonify({"error": "不能刪除自己的管理員帳號"}), 400
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        return jsonify({"ok": True})


@app.delete("/api/admin/messages/<int:msg_id>")
def api_admin_delete_message(msg_id):
    with get_db() as conn:
        me = get_current_user(conn)
        if not me:
            return jsonify({"error": "未登入"}), 401
        if not me["is_admin"]:
            return jsonify({"error": "需要管理員權限"}), 403
        conn.execute("DELETE FROM messages WHERE id = ?", (msg_id,))
        return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
