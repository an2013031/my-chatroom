<!DOCTYPE html>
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
  <input id="auth-pass" type="password" placeholder="密碼（至少 4 碼）" autocomplete="current-password">
  <input id="auth-name" placeholder="顯示名稱（註冊用，選填）" style="display:none;">
  <div id="auth-err" class="err"></div>
  <button id="auth-submit" class="btn" type="button">登入</button>
</div>

<div id="app">
  <header>
    <div id="header-title" class="header-title">好友</div>
    <div id="header-code" class="pill">邀請碼：-----</div>
  </header>

  <section id="view-friends" class="view active">
    <div class="add-box">
      <input id="invite-input" maxlength="5" placeholder="輸入 5 碼邀請碼">
      <button id="add-friend-btn" class="btn" type="button">加好友</button>
    </div>
    <div id="friend-msg" class="err" style="padding: 6px 16px 0;"></div>
    <div id="friend-list"></div>
  </section>

  <section id="view-chat" class="view">
    <div id="chat-peer" style="padding:10px 16px;border-bottom:1px solid var(--border);color:var(--muted);font-size:0.9rem;">
      請先到「好友」分頁選擇一位好友開始聊天
    </div>
    <div id="chat-messages" class="chat-messages"></div>
    <form id="chat-form" class="chat-form">
      <input id="chat-input" maxlength="200" placeholder="輸入訊息..." autocomplete="off">
      <button class="btn" type="submit">送出</button>
    </form>
  </section>

  <section id="view-profile" class="view">
    <div class="profile-box">
      <div class="code-card">
        <div>
          <div style="font-size:0.8rem;color:var(--muted);">你的 5 碼邀請碼</div>
          <div id="my-code" class="code-val">-----</div>
        </div>
        <button id="copy-code-btn" class="btn secondary" style="width:auto;padding:8px 14px;" type="button">複製</button>
      </div>
      <label style="font-size:0.85rem;color:var(--muted);">顯示名稱</label>
      <input id="profile-name" maxlength="20" placeholder="輸入新名字">
      <label style="font-size:0.85rem;color:var(--muted);">選擇頭像</label>
      <div id="avatar-grid" class="avatar-grid"></div>
      <div id="profile-msg" class="err" style="color:#34d399;"></div>
      <button id="save-profile-btn" class="btn" type="button">儲存個人檔案</button>
      <button id="logout-btn" class="btn secondary" type="button">登出</button>
    </div>
  </section>

  <nav>
    <button data-view="friends" class="active" type="button">👥 好友</button>
    <button data-view="chat" type="button">💬 聊天</button>
    <button data-view="profile" type="button">🪪 個人</button>
  </nav>
</div>

<script>
const AVATARS = ["🦊", "🐼", "⚡", "🌙", "🎧", "🔥", "🍀", "🛸"];
let me = null;
let authMode = "login";
let activeFriend = null;
let selectedAvatar = "🦊";
let pollTimer = null;

function esc(s) {
  return String(s).replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "請求失敗");
  return data;
}

function switchView(name) {
  document.querySelectorAll(".view").forEach(v => v.classList.toggle("active", v.id === "view-" + name));
  document.querySelectorAll("nav button").forEach(b => b.classList.toggle("active", b.dataset.view === name));
  const titles = { friends: "好友", chat: activeFriend ? activeFriend.display_name : "聊天", profile: "個人檔案" };
  document.getElementById("header-title").textContent = titles[name];
  if (name === "friends") loadFriends();
  if (name === "chat" && activeFriend) loadMessages();
}

document.querySelectorAll("nav button").forEach(b => b.onclick = () => switchView(b.dataset.view));

function setAuthMode(mode) {
  authMode = mode;
  document.getElementById("tab-login").classList.toggle("active", mode === "login");
  document.getElementById("tab-register").classList.toggle("active", mode === "register");
  document.getElementById("auth-name").style.display = mode === "register" ? "block" : "none";
  document.getElementById("auth-submit").textContent = mode === "login" ? "登入" : "申請並取得 5 碼邀請碼";
  document.getElementById("auth-err").textContent = "";
}
document.getElementById("tab-login").onclick = () => setAuthMode("login");
document.getElementById("tab-register").onclick = () => setAuthMode("register");

document.getElementById("auth-submit").onclick = async () => {
  const username = document.getElementById("auth-user").value.trim();
  const password = document.getElementById("auth-pass").value;
  const display_name = document.getElementById("auth-name").value.trim();
  const errEl = document.getElementById("auth-err");
  errEl.textContent = "";
  try {
    const endpoint = authMode === "login" ? "/api/auth/login" : "/api/auth/register";
    const data = await api(endpoint, {
      method: "POST",
      body: JSON.stringify({ username, password, display_name })
    });
    enterApp(data.user);
  } catch (e) {
    errEl.textContent = e.message;
  }
};

function renderAvatarGrid() {
  const grid = document.getElementById("avatar-grid");
  grid.innerHTML = "";
  AVATARS.forEach(em => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "av-btn" + (em === selectedAvatar ? " active" : "");
    btn.textContent = em;
    btn.onclick = () => { selectedAvatar = em; renderAvatarGrid(); };
    grid.appendChild(btn);
  });
}

function enterApp(user) {
  me = user;
  selectedAvatar = user.avatar_emoji || "🦊";
  document.getElementById("auth-screen").style.display = "none";
  document.getElementById("app").style.display = "flex";
  document.getElementById("header-code").textContent = "邀請碼：" + user.invite_code;
  document.getElementById("my-code").textContent = user.invite_code;
  document.getElementById("profile-name").value = user.display_name;
  renderAvatarGrid();
  loadFriends();
  clearInterval(pollTimer);
  pollTimer = setInterval(() => {
    if (document.getElementById("view-chat").classList.contains("active") && activeFriend) {
      loadMessages();
    }
  }, 2000);
}

async function loadFriends() {
  const data = await api("/api/friends");
  const list = document.getElementById("friend-list");
  if (!data.friends.length) {
    list.innerHTML = '<div style="padding:24px;color:var(--muted);text-align:center;">還沒有好友，輸入對方的 5 碼邀請碼加好友吧。</div>';
    return;
  }
  list.innerHTML = data.friends.map(f => `
    <div class="friend-item" data-id="${f.id}">
      <div class="ring-avatar"><span>${esc(f.avatar_emoji)}</span></div>
      <div>
        <div style="font-weight:700;">${esc(f.display_name)}</div>
        <div style="font-size:0.78rem;color:var(--muted);">@${esc(f.username)} · 碼 ${esc(f.invite_code)}</div>
      </div>
    </div>
  `).join("");
  list.querySelectorAll(".friend-item").forEach(el => {
    el.onclick = () => {
      const fid = Number(el.dataset.id);
      activeFriend = data.friends.find(x => x.id === fid);
      document.getElementById("chat-peer").textContent = `${activeFriend.avatar_emoji} ${activeFriend.display_name}（@${activeFriend.username}）`;
      switchView("chat");
      loadMessages();
    };
  });
}

document.getElementById("add-friend-btn").onclick = async () => {
  const code = document.getElementById("invite-input").value.trim().toUpperCase();
  const msg = document.getElementById("friend-msg");
  msg.style.color = "#f87171";
  msg.textContent = "";
  try {
    const res = await api("/api/friends/add", { method: "POST", body: JSON.stringify({ invite_code: code }) });
    msg.style.color = "#34d399";
    msg.textContent = `已與 ${res.friend.display_name} 成為好友！`;
    document.getElementById("invite-input").value = "";
    loadFriends();
  } catch (e) {
    msg.textContent = e.message;
  }
};

async function loadMessages() {
  if (!activeFriend) return;
  const data = await api(`/api/messages?peer_id=${activeFriend.id}`);
  const box = document.getElementById("chat-messages");
  box.innerHTML = data.messages.map(m => {
    const isSelf = Number(m.sender_id) === Number(me.id);
    return `
      <div class="row ${isSelf ? "self" : "other"}">
        <div class="mini-av">${esc(m.sender_avatar)}</div>
        <div>
          <div class="bubble">${esc(m.text)}</div>
          <div class="meta">${esc(m.sender_name)} · ${esc(m.time_str)}</div>
        </div>
      </div>
    `;
  }).join("");
  box.scrollTop = box.scrollHeight;
}

document.getElementById("chat-form").onsubmit = async (e) => {
  e.preventDefault();
  if (!activeFriend) return alert("請先選擇好友");
  const input = document.getElementById("chat-input");
  const text = input.value.trim();
  if (!text) return;
  await api("/api/messages", { method: "POST", body: JSON.stringify({ receiver_id: activeFriend.id, text }) });
  input.value = "";
  loadMessages();
};

document.getElementById("save-profile-btn").onclick = async () => {
  const display_name = document.getElementById("profile-name").value.trim();
  const msg = document.getElementById("profile-msg");
  try {
    const res = await api("/api/profile", {
      method: "PUT",
      body: JSON.stringify({ display_name, avatar_emoji: selectedAvatar })
    });
    me = res.user;
    msg.textContent = "已儲存！";
  } catch (e) {
    msg.style.color = "#f87171";
    msg.textContent = e.message;
  }
};

document.getElementById("copy-code-btn").onclick = async () => {
  try { await navigator.clipboard.writeText(me.invite_code); } catch (_) {}
  document.getElementById("copy-code-btn").textContent = "已複製";
  setTimeout(() => document.getElementById("copy-code-btn").textContent = "複製", 1200);
};

document.getElementById("logout-btn").onclick = async () => {
  await api("/api/auth/logout", { method: "POST" });
  location.reload();
};

(async () => {
  try {
    const data = await api("/api/me");
    if (data.user) enterApp(data.user);
  } catch (_) {}
})();
</script>
</body>
</html>
