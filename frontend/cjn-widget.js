(function () {
  if (document.getElementById("cjn-w-launcher")) return;

  const scriptTag = document.currentScript;
  const API_BASE = (scriptTag && scriptTag.dataset.apiUrl) || "http://127.0.0.1:8000";
  const CHAT_URL = `${API_BASE}/chat`;

  let threadId = localStorage.getItem("cjn_thread_id") || "web-" + crypto.randomUUID();
  localStorage.setItem("cjn_thread_id", threadId);

  let selectedRoleHint = null;
  let isSending = false;

  const style = document.createElement("style");
  style.textContent = `
    #cjn-w-launcher {
      position: fixed; bottom: 24px; right: 24px; background: #2563eb; color: #fff;
      border: none; border-radius: 999px; padding: 14px 20px; font-size: 15px;
      font-weight: 600; cursor: pointer; box-shadow: 0 10px 25px rgba(37,99,235,0.35);
      display: flex; align-items: center; gap: 8px; z-index: 99998;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      transition: transform 0.15s ease, background 0.15s ease;
    }
    #cjn-w-launcher:hover { background: #1d4ed8; transform: translateY(-2px); }
    #cjn-w-window {
      position: fixed; bottom: 86px; right: 24px; width: 380px; max-width: calc(100vw - 32px);
      height: 540px; max-height: calc(100vh - 110px); background: #fff; border: 1px solid #e2e8f0;
      border-radius: 16px; box-shadow: 0 20px 40px rgba(15,23,42,0.16); display: none;
      flex-direction: column; overflow: hidden; z-index: 99999;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }
    #cjn-w-window.open { display: flex; }
    .cjn-w-header {
      background: #0f172a; color: #fff; padding: 14px 16px; display: flex;
      justify-content: space-between; align-items: center;
    }
    .cjn-w-title { font-weight: 600; font-size: 15px; }
    .cjn-w-sub { font-size: 12px; color: #94a3b8; margin-top: 2px; }
    .cjn-w-actions { display: flex; gap: 6px; }
    .cjn-w-hbtn {
      background: rgba(255,255,255,0.14); border: none; color: #fff; border-radius: 6px;
      padding: 4px 8px; font-size: 12px; cursor: pointer;
    }
    .cjn-w-hbtn:hover { background: rgba(255,255,255,0.25); }
    .cjn-w-roles {
      display: flex; gap: 6px; padding: 10px 12px; background: #f1f5f9;
      border-bottom: 1px solid #e2e8f0; overflow-x: auto;
    }
    .cjn-w-pill {
      background: #fff; border: 1px solid #cbd5e1; color: #334155; border-radius: 999px;
      padding: 5px 11px; font-size: 12px; font-weight: 500; cursor: pointer; white-space: nowrap;
      transition: all 0.15s ease;
    }
    .cjn-w-pill:hover, .cjn-w-pill.active { background: #2563eb; border-color: #2563eb; color: #fff; }
    .cjn-w-pill:disabled { opacity: 0.6; cursor: not-allowed; }
    #cjn-w-messages {
      flex: 1; padding: 14px; overflow-y: auto; display: flex; flex-direction: column;
      gap: 10px; background: #f8fafc;
    }
    .cjn-w-msg {
      max-width: 85%; padding: 10px 13px; border-radius: 12px; font-size: 14px;
      line-height: 1.5; word-wrap: break-word;
    }
    .cjn-w-msg.bot {
      align-self: flex-start; background: #fff; border: 1px solid #e2e8f0;
      color: #1e293b; border-bottom-left-radius: 4px;
    }
    .cjn-w-msg.user {
      align-self: flex-end; background: #2563eb; color: #fff; border-bottom-right-radius: 4px;
    }
    .cjn-w-msg.bot a { color: #2563eb; font-weight: 600; text-decoration: underline; }
    .cjn-w-msg.bot code {
      background: #f1f5f9; padding: 1px 5px; border-radius: 4px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.5px; color: #0f172a;
    }
    .cjn-w-msg.bot h4 { font-size: 14px; font-weight: 700; margin: 6px 0 4px; color: #0f172a; }
    .cjn-w-badge {
      display: inline-block; font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em;
      background: #e2e8f0; color: #475569; padding: 2px 6px; border-radius: 4px;
      margin-bottom: 4px; font-weight: 600;
    }
    .cjn-w-form { display: flex; padding: 10px; background: #fff; border-top: 1px solid #e2e8f0; gap: 8px; }
    #cjn-w-input {
      flex: 1; border: 1px solid #cbd5e1; border-radius: 8px; padding: 9px 12px;
      font-size: 14px; outline: none;
    }
    #cjn-w-input:focus { border-color: #2563eb; }
    #cjn-w-send {
      background: #2563eb; color: #fff; border: none; border-radius: 8px;
      padding: 0 16px; font-weight: 600; font-size: 14px; cursor: pointer;
    }
    #cjn-w-send:disabled { opacity: 0.55; cursor: not-allowed; }
  `;
  document.head.appendChild(style);

  const container = document.createElement("div");
  container.innerHTML = `
    <button id="cjn-w-launcher" aria-label="Open CJN Chat Assistant">💬 Ask CJN Assistant</button>
    <div id="cjn-w-window" role="dialog" aria-label="CJN AI Assistant">
      <div class="cjn-w-header">
        <div>
          <div class="cjn-w-title">CJN AI Assistant</div>
          <div class="cjn-w-sub">Live Jobs • Employer Slots • Campus Drives</div>
        </div>
        <div class="cjn-w-actions">
          <button class="cjn-w-hbtn" id="cjn-w-reset" title="Start new conversation">New</button>
          <button class="cjn-w-hbtn" id="cjn-w-close" title="Close chat">✕</button>
        </div>
      </div>
      <div class="cjn-w-roles">
        <button class="cjn-w-pill" data-role="candidate" data-prompt="Show me fresher IT jobs in Pune">🎓 Job Seeker</button>
        <button class="cjn-w-pill" data-role="employer" data-prompt="What are your Video JD pricing plans?">🏢 Employer</button>
        <button class="cjn-w-pill" data-role="college_tpo" data-prompt="How do we schedule a campus placement drive?">🏫 College TPO</button>
      </div>
      <div id="cjn-w-messages"></div>
      <form class="cjn-w-form" id="cjn-w-form">
        <input type="text" id="cjn-w-input" placeholder="Ask about jobs, pricing, or campus drives..." autocomplete="off" required />
        <button type="submit" id="cjn-w-send">Send</button>
      </form>
    </div>
  `;
  document.body.appendChild(container);

  const launcher = document.getElementById("cjn-w-launcher");
  const win = document.getElementById("cjn-w-window");
  const msgs = document.getElementById("cjn-w-messages");
  const form = document.getElementById("cjn-w-form");
  const input = document.getElementById("cjn-w-input");
  const sendBtn = document.getElementById("cjn-w-send");
  const rolePills = document.querySelectorAll(".cjn-w-pill");

  function fmt(text) {
    return text
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/^###\s+(.*)$/gm, "<h4>$1</h4>")
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
      .replace(/\*([^*]+)\*/g, "<em>$1</em>")
      .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
      .replace(/\n/g, "<br>");
  }

  function addMsg(sender, text, badge = null) {
    const div = document.createElement("div");
    div.className = `cjn-w-msg ${sender}`;
    let html = sender === "bot" && badge ? `<div class="cjn-w-badge">${badge.replace("_", " ")}</div><br>` : "";
    html += sender === "bot" ? fmt(text) : text.replace(/</g, "&lt;");
    div.innerHTML = html;
    msgs.appendChild(div);
    msgs.scrollTop = msgs.scrollHeight;
    return div;
  }

  function setBusy(busy) {
    isSending = busy;
    input.disabled = busy;
    sendBtn.disabled = busy;
    rolePills.forEach((p) => { p.disabled = busy; });
  }

  function greet() {
    msgs.innerHTML = "";
    addMsg("bot", "Namaste! Welcome to **Continuous Job Network (CJN)**. Select your role above or ask me about live openings, Video JD ad slots, or campus placement drives.");
  }

  launcher.onclick = () => {
    win.classList.toggle("open");
    if (win.classList.contains("open")) input.focus();
  };
  document.getElementById("cjn-w-close").onclick = () => win.classList.remove("open");
  document.getElementById("cjn-w-reset").onclick = () => {
    if (isSending) return;
    threadId = "web-" + crypto.randomUUID();
    localStorage.setItem("cjn_thread_id", threadId);
    selectedRoleHint = null;
    rolePills.forEach((p) => p.classList.remove("active"));
    greet();
  };

  rolePills.forEach((pill) => {
    pill.onclick = () => {
      if (isSending) return;
      rolePills.forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      selectedRoleHint = pill.dataset.role;
      send(pill.dataset.prompt);
    };
  });

  async function send(text) {
    if (!text.trim() || isSending) return;
    addMsg("user", text);
    input.value = "";
    setBusy(true);
    const typing = addMsg("bot", "Thinking...");
    try {
      const res = await fetch(CHAT_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          thread_id: threadId,
          message: text,
          initial_role_hint: selectedRoleHint,
        }),
      });
      if (!res.ok) {
        const errDetail = await res.text();
        throw new Error(`HTTP ${res.status}: ${errDetail}`);
      }
      const data = await res.json();
      typing.remove();
      addMsg("bot", data.reply, data.detected_role);
    } catch (e) {
      typing.remove();
      addMsg("bot", `⚠️ Error: ${e.message}`);
    } finally {
      setBusy(false);
      input.focus();
    }
  }

  form.onsubmit = (e) => {
    e.preventDefault();
    send(input.value);
  };
  greet();
})();