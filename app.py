from flask import Flask, request, jsonify, render_template_string
from datetime import datetime

app = Flask(__name__)
messages = [{'user': '系統管理員', 'text': '歡迎來到永久即時匿名聊天室！在下方輸入訊息即可開始聊天。', 'time': datetime.now().strftime('%H:%M')}]

HTML = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>即時匿名聊天室</title>
    <style>
        body { font-family: -apple-system, sans-serif; background: #121212; color: #e0e0e0; margin: 0; display: flex; flex-direction: column; height: 100vh; }
        header { background: #1f1f1f; padding: 15px; text-align: center; font-weight: bold; font-size: 1.2em; border-bottom: 1px solid #333; }
        #chat-box { flex: 1; overflow-y: auto; padding: 15px; display: flex; flex-direction: column; gap: 10px; }
        .msg { background: #262626; padding: 10px 14px; border-radius: 12px; max-width: 80%; word-wrap: break-word; }
        .meta { font-size: 0.75em; color: #888; margin-bottom: 4px; }
        form { display: flex; gap: 8px; padding: 12px; background: #1f1f1f; border-top: 1px solid #333; }
        input { padding: 10px; border: none; border-radius: 8px; background: #2c2c2c; color: white; outline: none; }
        #user { width: 25%; }
        #text { flex: 1; }
        button { padding: 10px 18px; border: none; border-radius: 8px; background: #007bff; color: white; font-weight: bold; cursor: pointer; }
        button:hover { background: #0056b3; }
    </style>
</head>
<body>
    <header>💬 即時匿名聊天室</header>
    <div id="chat-box"></div>
    <form id="chat-form">
        <input type="text" id="user" placeholder="暱稱 (選填)" maxlength="15">
        <input type="text" id="text" placeholder="輸入想說的話..." required maxlength="200">
        <button type="submit">發送</button>
    </form>
    <script>
        const chatBox = document.getElementById('chat-box');
        function escapeHTML(str) {
            return str.replace(/[&<>'"]/g, tag => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[tag]));
        }
        async function loadMessages() {
            const res = await fetch('/api/messages');
            const data = await res.json();
            chatBox.innerHTML = data.map(m => `
                <div class="msg">
                    <div class="meta">${escapeHTML(m.user)} • ${m.time}</div>
                    <div>${escapeHTML(m.text)}</div>
                </div>
            `).join('');
        }
        document.getElementById('chat-form').onsubmit = async (e) => {
            e.preventDefault();
            const user = document.getElementById('user').value.trim() || '匿名同學';
            const text = document.getElementById('text').value.trim();
            if (!text) return;
            await fetch('/api/messages', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({user, text})
            });
            document.getElementById('text').value = '';
            loadMessages();
            setTimeout(() => chatBox.scrollTop = chatBox.scrollHeight, 100);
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
    if request.method == 'POST':
        data = request.get_json()
        user = str(data.get('user', '匿名同學'))[:15]
        text = str(data.get('text', ''))[:200]
        if text:
            messages.append({'user': user, 'text': text, 'time': datetime.now().strftime('%H:%M')})
            if len(messages) > 50:
                messages.pop(0)
        return jsonify({'status': 'ok'})
    return jsonify(messages)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
