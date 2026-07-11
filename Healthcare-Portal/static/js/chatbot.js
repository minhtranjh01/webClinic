/* ==========================================================
   chatbot.js — AI Chatbot widget logic
   Handles: floating popup, full-page chat, typing animation,
   chat history rendering, suggested questions, enter-to-send
   ========================================================== */

document.addEventListener("DOMContentLoaded", () => {
  initFloatingChatbot();
  initFullPageChatbot();
});

/* ---------------- Floating Widget ---------------- */
function initFloatingChatbot() {
  const toggleBtn = document.getElementById("chatbot-toggle-btn");
  const popup = document.getElementById("chatbot-popup");
  const closeBtn = document.getElementById("chatbot-close-btn");
  const form = document.getElementById("chatbot-form");
  const input = document.getElementById("chatbot-input");
  const messages = document.getElementById("chatbot-messages");
  const suggestions = document.getElementById("chatbot-suggestions");

  if (!toggleBtn || !popup) return;

  let welcomed = false;

  toggleBtn.addEventListener("click", () => {
    popup.classList.toggle("open");
    if (popup.classList.contains("open") && !welcomed) {
      welcomed = true;
      loadHistoryOrWelcome(messages);
    }
  });

  closeBtn?.addEventListener("click", () => popup.classList.remove("open"));

  form?.addEventListener("submit", (e) => {
    e.preventDefault();
    sendMessage(input, messages);
  });

  suggestions?.querySelectorAll(".suggestion-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      input.value = chip.textContent;
      sendMessage(input, messages);
    });
  });
}

/* ---------------- Full Page Chat ---------------- */
function initFullPageChatbot() {
  const form = document.getElementById("fullpage-chatbot-form");
  const input = document.getElementById("fullpage-chatbot-input");
  const messages = document.getElementById("fullpage-chatbot-messages");
  const suggestions = document.getElementById("fullpage-chatbot-suggestions");

  if (!form || !messages) return;

  loadHistoryOrWelcome(messages);

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    sendMessage(input, messages);
  });

  suggestions?.querySelectorAll(".suggestion-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      input.value = chip.textContent;
      sendMessage(input, messages);
    });
  });
}

/* ---------------- Shared Logic ---------------- */
async function loadHistoryOrWelcome(container) {
  try {
    const res = await fetch("/api/chat/history");
    const history = await res.json();
    if (history && history.length) {
      history.forEach((turn) => appendMessage(container, turn.role === "user" ? "user" : "bot", turn.message));
      scrollToBottom(container);
      return;
    }
  } catch (err) {
    console.warn("Could not load chat history:", err);
  }
  appendMessage(
    container,
    "bot",
    "Hello! I'm your Provincial Health Assistant. Ask me about hospitals, doctors, services, vaccinations, or general health questions."
  );
}

async function sendMessage(input, container) {
  const text = input.value.trim();
  if (!text) return;

  appendMessage(container, "user", text);
  input.value = "";
  scrollToBottom(container);

  const typingEl = appendTyping(container);

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    });
    const data = await res.json();
    typingEl.remove();

    if (data.reply) {
      appendMessage(container, "bot", data.reply);
    } else {
      appendMessage(container, "bot", "Sorry, I couldn't process that. Please try again.");
    }
  } catch (err) {
    typingEl.remove();
    appendMessage(container, "bot", "I'm having trouble connecting right now. Please try again shortly.");
    console.error("Chat error:", err);
  }
  scrollToBottom(container);
}

function appendMessage(container, role, text) {
  const msg = document.createElement("div");
  msg.className = `msg ${role}`;
  msg.innerHTML = `
    <div class="msg-avatar"><i class="fa-solid ${role === "user" ? "fa-user" : "fa-robot"}"></i></div>
    <div class="msg-bubble"></div>
  `;
  msg.querySelector(".msg-bubble").textContent = text;
  container.appendChild(msg);
  scrollToBottom(container);
  return msg;
}

function appendTyping(container) {
  const msg = document.createElement("div");
  msg.className = "msg bot";
  msg.innerHTML = `
    <div class="msg-avatar"><i class="fa-solid fa-robot"></i></div>
    <div class="msg-bubble">
      <div class="typing-indicator"><span></span><span></span><span></span></div>
    </div>
  `;
  container.appendChild(msg);
  scrollToBottom(container);
  return msg;
}

function scrollToBottom(container) {
  container.scrollTop = container.scrollHeight;
}
