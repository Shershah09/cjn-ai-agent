(function () {
  if (document.getElementById("cjn-w-launcher")) return;

  const scriptTag = document.currentScript;
  const scriptOrigin =
    scriptTag && scriptTag.src ? new URL(scriptTag.src).origin : window.location.origin;
  const API_BASE = (scriptTag && scriptTag.dataset.apiUrl) || scriptOrigin;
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
      align-self: flex-start; background: #ffffff; color: #1e293b;
      border: 1px solid #e2e8f0; border-bottom-left-radius: 4px;
    }
    .cjn-w-msg.user {
      align-self: flex-end; background: #2563eb; color: #ffffff;
      border-bottom-right-radius: 4px;
    }
    .cjn-w-msg.error {
      align-self: flex-start; background: #fef2f2; color: #991b1b;
      border: 1px solid #fecaca;
    }
    .cjn-w-typing {
      align-self: flex-start; font-size: 12px; color: #64748b; padding: 4px 8px;
    }
    .cjn-w-form {
      display: flex; gap: 8px; padding: 10px 12px; background: #ffffff;
      border-top: 1px solid #e2e8f0;
    }
    #cjn-w-input {
      flex: 1; border: 1px solid #cbd5e1; border-radius: 8px; padding: 9px 12px;
      font-size: 14px; outline: none; font-family: inherit;
    }
    #cjn-w-input:focus { border-color: #2563eb; }
    #cjn-w-send {
      background: #2563eb; color: #fff; border: none; border-radius: 8px;
      padding: 0 16px; font-size: 14px; font-weight: 600; cursor: pointer;
    }
    #cjn-w-send:disabled { opacity: 0.6; cursor: not-allowed; }
  `;
  document.head.appendChild(style);

  const WELCOME_HTML =
    "Namaste! Welcome to <strong>Continuous Job Network (CJN)</strong>. Select your role above or ask me about live openings, Video JD ad slots, or campus placement drives.";

  const launcher = document.createElement("button");
  launcher.id = "cjn-w-launcher";
  launcher.innerHTML = `<span>💬</span><span>Ask CJN Assistant</span>`;

  const win = document.createElement("div");
  win.id = "cjn-w-window";
  win.innerHTML = `
    <div class="cjn-w-header">
      <div>
        <div class="cjn-w-title">CJN AI Assistant</div>
        <div class="cjn-w-sub">Live Jobs • Employer Slots • Campus Drives</div>
      </div>
      <div class="cjn-w-actions">
        <button class="cjn-w-hbtn" id="cjn-w-reset" title="Start new conversation">New</button>
        <button class="cjn-w-hbtn" id="cjn-w-close" title="Close">✕</button>
      </div>
    </div>
    <div class="cjn-w-roles">
      <button class="cjn-w-pill" data-role="candidate">🎓 Job Seeker</button>
      <button class="cjn-w-pill" data-role="employer">🏢 Employer</button>
      <button class="cjn-w-pill" data-role="college_tpo">🏫 College TPO</button>
    </div>
    <div id="cjn-w-messages">
      <div class="cjn-w-msg bot">${WELCOME_HTML}</div>
    </div>
    <form class="cjn-w-form" id="cjn-w-form">
      <input id="cjn-w-input" type="text" placeholder="Ask about jobs, pricing, or campus drives." autocomplete="off" />
      <button id="cjn-w-send" type="submit">Send</button>
    </form>
  `;

  document.body.appendChild(launcher);
  document.body.appendChild(win);

  const messagesEl = document.getElementById("cjn-w-messages");
  const formEl = document.getElementById("cjn-w-form");
  const inputEl = document.getElementById("cjn-w-input");
  const sendBtn = document.getElementById("cjn-w-send");
  const rolePills = win.querySelectorAll(".cjn-w-pill");

  function formatReply(text) {
    const escaped = text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
    return escaped
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/\n/g, "<br>");
  }

  function appendMessage(text, type) {
    const div = document.createElement("div");
    div.className = `cjn-w-msg ${type}`;
    if (type === "bot") {
      div.innerHTML = formatReply(text);
    } else if (type === "error") {
      div.textContent = `⚠️ ${text}`;
    } else {
      div.textContent = text;
    }
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    return div;
  }

  launcher.addEventListener("click", () => {
    win.classList.toggle("open");
    if (win.classList.contains("open")) inputEl.focus();
  });

  document.getElementById("cjn-w-close").addEventListener("click", () => {
    win.classList.remove("open");
  });

  document.getElementById("cjn-w-reset").addEventListener("click", () => {
    threadId = "web-" + crypto.randomUUID();
    localStorage.setItem("cjn_thread_id", threadId);
    selectedRoleHint = null;
    rolePills.forEach((p) => p.classList.remove("active"));
    messagesEl.innerHTML = `<div class="cjn-w-msg bot">${WELCOME_HTML}</div>`;
  });

  rolePills.forEach((pill) => {
    pill.addEventListener("click", () => {
      rolePills.forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      selectedRoleHint = pill.dataset.role;
      inputEl.focus();
    });
  });

  formEl.addEventListener("submit", async (e) => {
    e.preventDefault();
    const message = inputEl.value.trim();
    if (!message || isSending) return;

    isSending = true;
    inputEl.value = "";
    inputEl.disabled = true;
    sendBtn.disabled = true;

    appendMessage(message, "user");

    const typingEl = document.createElement("div");
    typingEl.className = "cjn-w-typing";
    typingEl.textContent = "CJN Assistant is typing...";
    messagesEl.appendChild(typingEl);
    messagesEl.scrollTop = messagesEl.scrollHeight;

    try {
      const res = await fetch(CHAT_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          thread_id: threadId,
          message,
          initial_role_hint: selectedRoleHint,
        }),
      });

      typingEl.remove();

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Server error (${res.status})`);
      }

      const data = await res.json();
      if (data.detected_role && ["candidate", "employer", "college_tpo"].includes(data.detected_role)) {
        selectedRoleHint = data.detected_role;
        rolePills.forEach((p) => {
          p.classList.toggle("active", p.dataset.role === data.detected_role);
        });
      }
      appendMessage(data.reply, "bot");
    } catch (err) {
      typingEl.remove();
      appendMessage(`Error: ${err.message}`, "error");
    } finally {
      isSending = false;
      inputEl.disabled = false;
      sendBtn.disabled = false;
      inputEl.focus();
    }
  });
})();