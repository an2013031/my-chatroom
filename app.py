from flask import Flask, request, jsonify, render_template_string
from datetime import datetime, timezone, timedelta
import time

app = Flask(__name__)

# 設定台灣時區 (UTC+8)
TW_TZ = timezone(timedelta(hours=8))

def get_tw_time():
    return datetime.now(TW_TZ).strftime('%H:%M')

# 訊息加入唯一 id，方便前端做平滑增量更新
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

# 簡單的防洗版冷卻紀錄 {ip: last_post_timestamp}
last_post_time = {}

HTML = """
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

        /* 頂部標題列 */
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
        .header-left {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .title {
            font-weight: 700;
            font-size: 1.05rem;
            letter-spacing: 0.3px;
        }
        .status-badge {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            font-size: 0.72rem;
            color: #34d399;
            background: rgba(16, 185, 129, 0.12);
            padding: 3px 8px;
            border-radius: 999px;
            border: 1px solid rgba(16, 185, 129, 0.25);
        }
        .status-dot {
            width: 6px;
            height: 6px;
            background: #10b981;
            border-radius: 50%;
            box-shadow: 0 0 6px #10b981;
        }
        .icon-btn {
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid var(--border);
            color: var(--text-main);
            padding: 6px 10px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 0.85rem;
            transition: background 0.2s;
        }
        .icon-btn:hover { background: rgba(255, 255, 255, 0.12); }

        /* 聊天內容區 */
        #chat-box {
            flex: 1;
            overflow-y: auto;
            padding: 18px 16px;
            display: flex;
            flex-direction: column;
            gap: 14px;
            scroll-behavior: smooth;
        }
        #chat-box::-webkit-scrollbar { width: 6px; }
        #chat-box::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.12); border-radius: 3px; }

        .msg-row {
            display: flex;
            align-items: flex-end;
            gap: 10px;
            max-width: 85%;
            animation: fadeIn 0.22s ease-out;
        }
        .msg-row.self {
            align-self: flex-end;
            flex-direction: row-reverse;
        }
        .msg-row.other {
            align-self: flex-start;
        }
        .msg-row.system {
            align-self: center;
            max-width: 92%;
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(6px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .avatar {
            width: 34px;
            height: 34px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 0.9rem;
            color: #fff;
            flex-shrink: 0;
            box-shadow: 0 2px 6px rgba(0,0,0,0.3);
        }

        .msg-content {
            display: flex;
            flex-direction: column;
            gap: 4px;
        }
        .msg-row.self .msg-content { align-items: flex-end; }
        .msg-row.other .msg-content { align-items: flex-start; }

        .meta {
            font-size: 0.72rem;
            color: var(--text-muted);
            padding: 0 4px;
        }
        .bubble {
            padding: 10px 14px;
            border-radius: 16px;
            line-height: 1.48;
            font-size: 0.95rem;
            word-wrap: break-word;
            white-space: pre-wrap;
            box-shadow: 0 2px 8px rgba(0,0,0,0.2);
        }
        .msg-row.other .bubble {
            background: var(--bg-msg-other);
            border: 1px solid var(--border);
            border-bottom-left-radius: 4px;
        }
        .msg-row.self .bubble {
            background: var(--bg-msg-self);
            color: #fff;
            border-bottom-right-radius: 4px;
        }
        .msg-row.system .bubble {
            background: var(--bg-msg-sys);
            border: 1px solid rgba(245, 158, 11, 0.3);
            color: #fcd34d;
            font-size: 0.85rem;
            text-align: center;
            border-radius: 12px;
        }
        .bubble a {
            color: #93c5fd;
            text-decoration: underline;
            word-break: break-all;
        }
        .msg-row.self .bubble a { color: #fef08a; }

        /* 浮動新訊息提示 */
        #new-msg-btn {
            display: none;
            position: fixed;
            bottom: 92px;
            left: 50%;
            transform: translateX(-50%);
            background: #2563eb;
            color: white;
            border: none;
            padding: 7px 14px;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 600;
            box-shadow: 0 4px 14px rgba(37, 99, 235, 0.45);
            cursor: pointer;
            z-index: 20;
        }

        /* Emoji 選單 */
        #emoji-picker {
            display: none;
            position: fixed;
            bottom: 84px;
            left: 16px;
            background: #1e222a;
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 8px;
            box-shadow: 0 8px 24px rgba(0,0,0,0.45);
            z-index: 25;
            grid-template-columns: repeat(6, 1fr);
            gap: 4px;
        }
        .emoji-item {
            background: transparent;
            border: none;
            font-size: 1.3rem;
            padding: 6px;
            border-radius: 8px;
            cursor: pointer;
        }
        .emoji-item:hover { background: rgba(255,255,255,0.1); }

        /* 底部輸入區 */
        .input-wrapper {
            background: var(--bg-card);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border-top: 1px solid var(--border);
            padding: 10px 14px 14px;
        }
        .toolbar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 6px;
            font-size: 0.75rem;
            color: var(--text-muted);
            padding: 0 2px;
        }
        form {
            display: flex;
            gap: 8px;
            align-items: center;
        }
        input {
            padding: 11px 12px;
            border: 1px solid var(--border);
            border-radius: 10px;
            background: rgba(15, 17, 21, 0.7);
            color: white;
            outline: none;
            font-size: 0.94rem;
            transition: border-color 0.2s;
        }
        input:focus { border-color: var(--accent); }
        #user { width: 110px; flex-shrink: 0; }
        #text { flex: 1; min-width: 0; }
        .emoji-toggle {
            background: rgba(255,255,255,0.06);
            border: 1px solid var(--border);
            color: white;
            width: 42px;
            height: 42px;
            border-radius: 10px;
            font-size: 1.15rem;
            cursor: pointer;
            flex-shrink: 0;
        }
        .send-btn {
            padding: 0 18px;
            height: 42px;
            border: none;
            border-radius: 10px;
            background: linear-gradient(135deg, #3b82f6, #2563eb);
            color: white;
            font-weight: 700;
            font-size: 0.92rem;
            cursor: pointer;
            flex-shrink: 0;
            transition: opacity 0.2s, transform 0.1s;
        }
        .send-btn:hover { opacity: 0.92; }
        .send-btn:active { transform: scale(0.96); }
        .send-btn:disabled { opacity: 0.5; cursor: not-allowed; }
    </style>
</head>
<body>
    <header>
        <div class="header-left">
            <span class="title">💬 即時匿名聊天室</span>
            <span class="status-badge"><span class="status-dot"></span> 連線中</span>
        </div>
        <div style="display:flex; gap:8px;">
            <button id="sound-toggle" class="icon-btn" title="切換提示音">🔊 音效開</button>
        </div>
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

        // 讀取 LocalStorage 記憶的暱稱與音效設定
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

        // 常用 Emoji 選單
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

        // 即時字數顯示
        textInput.addEventListener('input', () => {
            charCount.textContent = `${textInput.value.length} / 200`;
        });
        userInput.addEventListener('change', () => {
            localStorage.setItem('chat_nickname', userInput.value.trim());
        });

        // 清除分頁未讀提醒
        window.addEventListener('focus', () => {
            unreadCount = 0;
            document.title = originalTitle;
        });

        // 合成輕微提示音（無需外連音檔）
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

        // 防 XSS 跳脫 + 超連結自動轉 <a>
        function escapeHTML(str) {
            return str.replace(/[&<>'"]/g, tag => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[tag]));
        }
        function formatText(str) {
            const safe = escapeHTML(str);
            return safe.replace(/(https?:\\/\\/[^\\s<]+)/g, '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>');
        }

        // 根據暱稱產生固定顏色
        function getAvatarColor(name) {
            const colors = ['#ef4444','#f97316','#f59e0b','#10b981','#06b6d4','#3b82f6','#6366f1','#8b5cf6','#ec4899'];
            let hash = 0;
            for (let i = 0; i < name.length; i++) hash = name.charCodeAt(i) + ((hash << 5) - hash);
            return colors[Math.abs
