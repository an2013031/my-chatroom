from flask import Flask, request, jsonify, render_template_string
from datetime import datetime, timezone, timedelta
import time

app = Flask(__name__)

# 設定台灣時區 (UTC+8)
TW_TZ = timezone(timedelta(hours=8))

def get_tw_time():
    return datetime.now(TW_TZ).strftime('%H:%M')

next_id = 2
messages = [
    {
        'id': 1,
        'user': '系統管理員',
        'text': '歡迎來到全新升級版即時匿名聊天室！🎉\n支援氣泡區分、頭像色塊、Emoji 快捷鍵與超連結自動偵測。',
        'time': get_tw_time(),
        'system': True
    }
]

last_post_time = {}

HTML = r"""
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>即時匿名聊天室</title>
    <style>
        :root {
            --bg-main: #0f1115;
            --bg-card: rgba(28, 31, 38, 0.82);
            --bg-msg-other: #1e222a;
            --bg-msg-self: linear-gradient(135deg, #3b82f6, #2563eb);
            --bg-msg-sys: rgba(245, 158, 11, 0.12);
            --text-main: #f3f4f6;
            --text-muted: #9ca3af;
            --border: rgba(255, 255, 255, 0.08);
            --accent: #3b82f6;
        }
        * { box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans TC", sans-serif;
            background: var(--bg-main);
            background-image: radial-gradient(circle at top right, #1e293b 0%, transparent 45%),
                              radial-gradient(circle at bottom left, #172554 0%, transparent 40%);
            color: var(--text-main);
            margin: 0;
            display: flex;
            flex-direction: column;
            height: 100dvh;
            overflow: hidden;
        }
        header {
            background: var(--bg-card);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            padding: 12px 18px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            border-bottom: 1px solid var(--border);
            z-index: 10;
        }
        .header-left { display: flex; align-items: center; gap: 10px; }
        .title { font-weight: 700; font-size: 1.05rem; letter-spacing: 0.3px; }
        .status-badge {
            display: inline-flex; align-items: center; gap: 5px;
            font-size: 0.72rem; color: #34d399;
            background: rgba(16, 185, 129, 0.12);
            padding: 3px 8px; border-radius: 999px;
            border: 1px solid rgba(16, 185, 129, 0.25);
        }
        .status-dot {
            width: 6px; height: 6px; background: #10b981;
            border-radius: 50%; box-shadow: 0 0 6px #10b981;
        }
        .icon-btn {
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid var(--border); color: var(--text-main);
            padding: 6px 10px; border-radius: 8px; cursor: pointer; font-size: 0.85rem;
        }
        .icon-btn:hover { background: rgba(255, 255, 255, 0.12); }
        #chat-box {
            flex: 1; overflow-y: auto; padding: 18px 16px;
            display: flex; flex-direction: column; gap: 14px; scroll-behavior: smooth;
        }
        .msg-row {
            display: flex; align-items: flex-end; gap: 10px;
            max-width: 85%; animation: fadeIn 0.22s ease-out;
        }
        .msg-row.self { align-self: flex-end; flex-direction: row-reverse; }
        .msg-row.other { align-self: flex-start; }
        .msg-row.system { align-self: center; max-width: 92%; }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(6px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .avatar {
            width: 34px; height: 34px; border-radius: 50%;
            display: flex; align-items: center; justify-content: center;
            font-weight: 700; font-size: 0.9rem; color: #fff; flex-shrink: 0;
        }
        .msg-content { display: flex; flex-direction: column; gap: 4px; }
        .msg-row.self .msg-content { align-items: flex-end; }
        .msg-row.other .msg-content { align-items: flex-start; }
        .meta { font-size: 0.72rem; color: var(--text-muted); padding: 0 4px; }
        .bubble {
            padding: 10px 14px; border-radius: 16px; line-height: 1.48;
            font-size: 0.95rem; word-wrap: break-word; white-space: pre-wrap;
        }
        .msg-row.other .bubble {
            background: var(--bg-msg-other); border: 1px solid var(--border); border-bottom-left-radius: 4px;
        }
        .msg-row.self .bubble { background: var(--bg-msg-self); color: #fff; border-bottom-right-radius: 4px; }
        .msg-row.system .bubble {
            background: var(--bg-msg-sys); border: 1px solid rgba(245, 158, 11, 0.3);
            color: #fcd34d; font-size: 0.85rem; text-align: center; border-radius: 12px;
        }
        .bubble a { color: #93c5fd; text-decoration: underline; word-break: break-all; }
        .msg-row.self .bubble a { color: #fef08a; }
        #new-msg-btn {
            display: none; position: fixed; bottom: 92px; left: 50%; transform: translateX(-50%);
            background: #2563eb; color: white; border: none; padding: 7px 14px;
            border-radius: 999px; font-size: 0.82rem; font-weight: 600; cursor: pointer; z-index: 20;
        }
        #emoji-picker {
            display: none; position: fixed; bottom: 84px; left: 16px;
            background: #1e222a; border: 1px solid var(--border); border-radius: 12px;
            padding: 8px; z-index: 25; grid-template-columns: repeat(6, 1fr); gap: 4px;
        }
        .emoji-item {
            background: transparent; border: none; font-size: 1.3rem;
            padding: 6px; border-radius: 8px; cursor: pointer;
        }
        .emoji-item:hover { background: rgba(255,255,255,0.1); }
        .input-wrapper {
            background: var(--bg-card); backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border-top: 1px solid var(--border); padding: 10px 14px 14px;
        }
        .toolbar {
            display: flex; justify-content: space-between; align-items: center;
            margin-bottom: 6px; font-size: 0.75rem; color: var(--text-muted); padding: 0 2px;
        }
        form { display: flex; gap: 8px; align-items: center; }
        input {
            padding: 11px 12px; border: 1px solid var(--border); border-radius: 10px;
            background: rgba(15, 17, 21, 0.7); color: white; outline: none; font-size: 0.94rem;
        }
        input:focus { border-color: var(--accent); }
        #user { width: 110px; flex-shrink: 0; }
        #text { flex: 1; min-width: 0; }
        .emoji-toggle {
            background: rgba(255,255,255,0.06); border: 1px solid var(--border); color: white;
            width: 42px; height: 42px; border-radius: 10px; font-size: 1.15rem; cursor: pointer; flex-shrink: 0;
        }
        .send-btn {
            padding: 0 18px; height: 42px; border: none; border-radius: 10px;
            background: linear-gradient(135deg, #3b82f6, #2563eb);
            color: white; font-weight: 700; font-size: 0.92rem; cursor: pointer; flex-shrink: 0;
        }
        .send-btn:disabled { opacity: 0.5; cursor: not-allowed; }
    </style>
</head>
<body>
    <header>
        <div class="header-left">
            <span class="title">💬 即時匿名聊天室</span>
            <span class="status-badge"><span class="status-dot"></span> 連線中</span>
        </div>
        <button id="sound-toggle" class="icon-btn" title="切換提示音">🔊 音效開</button>
    </header>

    <div id="chat-box"></div>
    <button id="new-msg-btn">↓ 有新訊息</button>
    <div id="emoji-picker"></div>

    <div class="input-wrapper">
        <div class="toolbar">
            <span>提示：貼上網址會自動變成可點擊連結</span>
            <span id="char-count">0 / 200</span>
        </div>
        <form id="chat-form">
            <input type="text" id="user" placeholder="暱稱" maxlength="15">
            <button type="button" class="emoji-toggle" id="emoji-btn" title="插入表情">😊</button>
            <input type="text" id="text" placeholder="輸入想說的話..." required maxlength="200" autocomplete="off">
            <button type="submit" class="send-btn" id="send-btn">發送</button>
        </form>
    </div>

    <script>
        const chatBox = document.getElementById('chat-box');
        const userInput = document.getElementById('user');
        const textInput = document.getElementById('text');
        const charCount = document.getElementById('char-count');
        const newMsgBtn = document.getElementById('new-msg-btn');
        const soundBtn = document.getElementById('sound-toggle');
        const emojiBtn = document.getElementById('emoji-btn');
        const emojiPicker = document.getElementById('emoji-picker');
        const sendBtn = document.getElementById('send-btn');

        userInput.value = localStorage.getItem('chat_nickname') || '';
        let soundEnabled = localStorage.getItem('chat_sound') !== 'off';
        let lastRenderedId = 0;
        let unreadCount = 0;
        const originalTitle = document.title;

        function updateSoundBtn() {
            soundBtn.textContent = soundEnabled ? '🔊 音效開' : '🔇 靜音';
        }
        updateSoundBtn();
        soundBtn.onclick = () => {
            soundEnabled = !soundEnabled;
            localStorage.setItem('chat_sound', soundEnabled ? 'on' : 'off');
            updateSoundBtn();
        };

        const emojis = ['😀','😂','🤣','😍','😎','🤔','😭','😡','👍','👎','🙏','🔥','🎉','❤️','💯','✨','😅','😴'];
        emojis.forEach(em => {
            const b = document.createElement('button');
            b.type = 'button';
            b.className = 'emoji-item';
            b.textContent = em;
            b.onclick = () => {
                textInput.value += em;
                charCount.textContent = `${textInput.value.length} / 200`;
                emojiPicker.style.display = 'none';
                textInput.focus();
            };
            emojiPicker.appendChild(b);
        });
        emojiBtn.onclick = (e) => {
            e.stopPropagation();
            emojiPicker.style.display = emojiPicker.style.display === 'grid' ? 'none' : 'grid';
        };
        document.addEventListener('click', () => emojiPicker.style.display = 'none');
        emojiPicker.onclick = (e) => e.stopPropagation();

        textInput.addEventListener('input', () => {
            charCount.textContent = `${textInput.value.length} / 200`;
        });
        userInput.addEventListener('change', () => {
            localStorage.setItem('chat_nickname', userInput.value.trim());
        });

        window.addEventListener('focus', () => {
            unreadCount = 0;
            document.title = originalTitle;
        });

        function playNotificationSound() {
            if (!soundEnabled) return;
            try {
                const ctx = new (window.AudioContext || window.webkitAudioContext)();
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = 'sine';
                osc.frequency.setValueAtTime(660, ctx.currentTime);
                osc.frequency.exponentialRampToValueAtTime(880, ctx.currentTime + 0.08);
                gain.gain.setValueAtTime(0.06, ctx.currentTime);
                gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.18);
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start();
                osc.stop(ctx.currentTime + 0.18);
            } catch (e) {}
        }

        function escapeHTML(str) {
            return str.replace(/[&<>'"]/g, tag => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[tag]));
        }
        function formatText(str) {
            const safe = escapeHTML(str);
            return safe.replace(/(https?:\/\/[^\s<]+)/g, '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>');
        }
        function getAvatarColor(name) {
            const colors = ['#ef4444','#f97316','#f59e0b','#10b981','#06b6d4','#3b82f6','#6366f1','#8b5cf6','#ec4899'];
            let hash = 0;
            for (let i = 0; i < name.length; i++) hash = name.charCodeAt(i) + ((hash << 5) - hash);
            return colors[Math.abs(hash) % colors.length];
        }
        function isNearBottom() {
            return chatBox.scrollHeight - chatBox.scrollTop - chatBox.clientHeight < 120;
        }
        function scrollToBottom() {
            chatBox.scrollTop = chatBox.scrollHeight;
            newMsgBtn.style.display = 'none';
        }
        newMsgBtn.onclick = scrollToBottom;
        chatBox.addEventListener('scroll', () => {
            if (isNearBottom()) newMsgBtn.style.display = 'none';
        });

        async function loadMessages() {
            try {
                const res = await fetch('/api/messages');
                const data = await res.json();
                const currentNick = (userInput.value.trim() || '匿名同學');
                const wasAtBottom = isNearBottom();
                let hasNew = false;

                data.forEach(m => {
                    if (m.id <= lastRenderedId) return;
                    hasNew = true;
                    const row = document.createElement('div');
                    if (m.system) {
                        row.className = 'msg-row system';
                        row.innerHTML = `<div class="bubble"><strong>${escapeHTML(m.user)}</strong>：${formatText(m.text)} <span style="opacity:0.65;font-size:0.75em;margin-left:6px;">${m.time}</span></div>`;
                    } else {
                        const isSelf = (m.user === currentNick);
                        row.className = `msg-row ${isSelf ? 'self' : 'other'}`;
                        const firstChar = escapeHTML(m.user.charAt(0).toUpperCase());
                        const color = getAvatarColor(m.user);
                        row.innerHTML = `
                            <div class="avatar" style="background:${color}">${firstChar}</div>
                            <div class="msg-content">
                                <div class="meta">${escapeHTML(m.user)} • ${m.time}</div>
                                <div class="bubble">${formatText(m.text)}</div>
                            </div>
                        `;
                    }
                    chatBox.appendChild(row);
                    lastRenderedId = Math.max(lastRenderedId, m.id);
                });

                if (hasNew) {
                    if (wasAtBottom || data.length <= 1) {
                        scrollToBottom();
                    } else {
                        newMsgBtn.style.display = 'block';
                    }
                    if (data.length > 0 && lastRenderedId > 1 && document.hidden) {
                        unreadCount++;
                        document.title = `(${unreadCount}) 新訊息 - ${originalTitle}`;
                        playNotificationSound();
                    }
                }
            } catch (e) {}
        }

        document.getElementById('chat-form').onsubmit = async (e) => {
            e.preventDefault();
            const user = userInput.value.trim() || '匿名同學';
            const text = textInput.value.trim();
            if (!text) return;
            localStorage.setItem('chat_nickname', user);

            sendBtn.disabled = true;
            try {
                const res = await fetch('/api/messages', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({user, text})
                });
                if (res.status === 429) {
                    alert('發送太快了，請稍等 1 秒再試！');
                } else {
                    textInput.value = '';
                    charCount.textContent = '0 / 200';
                    await loadMessages();
                    scrollToBottom();
                }
            } finally {
                sendBtn.disabled = false;
                textInput.focus();
            }
        };

        loadMessages();
        setInterval(loadMessages, 2000);
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/api/messages', methods=['GET', 'POST'])
def handle_messages():
    global next_id
    if request.method == 'POST':
        ip = request.headers.get('X-Forwarded-For', request.remote_addr)
        now = time.time()
        if now - last_post_time.get(ip, 0) < 1.0:
            return jsonify({'status': 'error', 'msg': 'too fast'}), 429
        last_post_time[ip] = now

        data = request.get_json(silent=True) or {}
        user = str(data.get('user', '匿名同學')).strip()[:15] or '匿名同學'
        text = str(data.get('text', '')).strip()[:200]
        if text:
            messages.append({
                'id': next_id,
                'user': user,
                'text': text,
                'time': get_tw_time(),
                'system': False
            })
            next_id += 1
            if len(messages) > 50:
                messages.pop(0)
        return jsonify({'status': 'ok'})
    return jsonify(messages)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
    
