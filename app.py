import os
import secrets
import sqlite3
import string
import time
from datetime import datetime, timedelta, timezone
from flask import Flask, jsonify, make_response, render_template_string, request
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", secrets.token_hex(16))

DB_PATH = os.environ.get("DB_PATH", "chatroom.db")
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
            """
        )


def generate_invite_code(conn):
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(5))
        row = conn.execute("SELECT 1 FROM users WHERE invite_code = ?", (code,)).fetchone()
        if not row:
            return code


def get_current_user(conn):
    token = request.cookies.get("session_token") or request.headers.get("X-Session-Token", "")
    if not token:
        return None
    row = conn.execute(
        """
        SELECT u.id, u.username, u.display_name, u.invite_code, u.avatar_emoji
        FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token = ?
        """,
        (token,),
    ).fetchone()
    return dict(row) if row else None


init_db()

HTML = r"""<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>IG 感好友聊天室</title>
<style>
  :root {
    --bg: #0b0d12;
    --panel: #141821;
    --panel-2: #1c2230;
    --border: rgba(255,255,255,0.09);
    --text: #f3f4f6;
    --muted: #9ca3af;
    --accent: #3b82f6;
    --grad: linear-gradient(135deg, #f59e0b, #ec4899, #6366f1);
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; height: 100dvh; display: flex; flex-direction: column;
    background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans TC", sans-serif;
  }
  .auth-wrap {
    margin: auto; width: min(92vw, 380px); background: var(--panel);
    border: 1px solid var(--border); border-radius: 20px; padding: 24px;
    display: flex; flex-direction: column; gap: 12px;
  }
  .brand { font-size: 1.35rem; font-weight: 800; text-align: center; letter-spacing: 0.5px; }
  .tabs-auth { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; background: var(--bg); padding: 4px; border-radius: 12px; }
  .tabs-auth button {
    border: none; background: transparent; color: var(--muted); padding: 8px; border-radius: 9px; font-weight: 700; cursor: pointer;
  }
  .tabs-auth button.active { background: var(--panel-2); color: var(--text); }
  input {
    width: 100%; padding: 11px 13px; border-radius: 12px; border: 1px solid var(--border);
    background: var(--bg); color: var(--text); outline: none; font-size: 0.95rem;
  }
  input:focus { border-color: var(--accent); }
  .btn {
    width: 100%; padding: 11px 14px; border: none; border-radius: 12px;
    background: var(--accent); color: #fff; font-weight: 700; cursor: pointer; font-size: 0.95rem;
  }
  .btn.secondary { background: var(--panel-2); border: 1px solid var(--border); }
  .err { color: #f87171; font-size: 0.85rem; min-height: 18px; }

  #app { display: none; flex-direction: column; height: 100dvh; }
  header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 12px 16px; background: var(--panel); border-bottom: 1px solid var(--border);
  }
  .header-title { font-weight: 800; font-size: 1.05rem; }
  .pill {
    font-size: 0.78rem; padding: 4px 10px; border-radius: 999px;
    background: var(--panel-2); border: 1px solid var(--border); color: var(--muted);
  }
  .view { flex: 1; overflow-y: auto; display: none; flex-direction: column; }
  .view.active { display: flex; }

  /* 好友頁 */
  .add-box { display: flex; gap: 8px; padding: 14px 16px; border-bottom: 1px solid var(--border); }
  .add-box input { text-transform: uppercase; letter-spacing: 2px; font-weight: 700; }
  .add-box button { width: auto; padding: 0 16px; flex-shrink: 0; }
  .friend-item {
    display: flex; align-items: center; gap: 12px; padding: 12px 16px;
    border-bottom: 1px solid var(--border); cursor: pointer;
  }
  .friend-item:hover { background: var(--panel); }
  .ring-avatar {
    width: 44px; height: 44px; border-radius: 50%; padding: 2px;
    background: var(--grad); display: flex; align-items: center; justify-content: center; flex-shrink: 0;
  }
  .ring-avatar span {
    width: 100%; height: 100%; border-radius: 50%; background: var(--panel);
    display: flex; align-items: center; justify-content: center; font-size: 1.25rem;
  }

  /* 聊天頁 */
  .chat-messages {
    flex: 1; overflow-y: auto; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px;
  }
  .row { display: flex; align-items: flex-end; gap: 8px; max-width: 82%; }
  .row.self { align-self: flex-end; flex-direction: row-reverse; }
  .row.other { align-self: flex-start; }
  .mini-av {
    width: 30px; height: 30px; border-radius: 50%; background: var(--panel-2);
    display: flex; align-items: center; justify-content: center; flex-shrink: 0; font-size: 1rem;
  }
  .bubble {
    padding: 9px 13px; border-radius: 18px; line-height: 1.45; white-space: pre-wrap; word-break: break-word;
    background: var(--panel-2); border: 1px solid var(--border);
  }
  .row.self .bubble { background: var(--accent); border: none; color: #fff; }
  .meta { font-size: 0.7rem; color: var(--muted); margin-top: 3px; }
  .chat-form {
    display: flex; gap: 8px; padding: 10px 12px; background: var(--panel); border-top: 1px solid var(--border);
  }
  .chat-form button { width: auto; padding: 0 16px; }

  /* 個人頁 */
  .profile-box { padding: 20px 16px; display: flex; flex-direction: column; gap: 14px; max-width: 460px; width: 100%; margin: 0 auto; }
  .code-card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 16px;
    padding: 16px; display: flex; align-items: center; justify-content: space-between;
  }
  .code-val { font-size: 1.5rem; font-weight: 900; letter-spacing: 5px; color: #93c5fd; }
  .avatar-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
  .av-btn {
    padding: 10px; border-radius: 12px; border: 1px solid var(--border);
    background: var(--panel); font-size: 1.4rem; cursor: pointer;
  }
  .av-btn.active { border-color: var(--accent); background: var(--panel-2); }

  /* 底部三頁籤 */
  nav {
    display: grid; grid-template-columns: repeat(3, 1fr);
    background: var(--panel); border-top: 1px solid var(--border);
  }
  nav button {
    border: none; background: transparent; color: var(--muted); padding: 12px 6px;
    font-weight: 700; font-size: 0.88rem; cursor: pointer;
  }
  nav button.active { color: var(--text); border-top: 2px solid var(--accent); }
</style>
</head>
<body>

<div id="auth-screen" class="auth-wrap">
  <div class="brand">✨ IG 感好友聊天室</div>
  <div class="tabs-auth">
    <button id="tab-login" class="active" type="button">登入</button>
    <button id="tab-register" type="button">申請帳號</button>
  </div>
  <input id="auth-user" placeholder="帳號（英數底線，3~20碼）" autocomplete="username">
  <input id="auth-pass" type="password" placeholder
  
