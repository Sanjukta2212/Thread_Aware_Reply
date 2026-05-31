const API = "http://localhost:8000";
const BTN_ID = "tar-btn";
const PANEL_ID = "tar-panel";

function getUserName() {
  return new Promise(resolve => {
    chrome.storage.sync.get("userName", d => resolve(d.userName || ""));
  });
}

function isThreadOpen() {
  return !!(
    document.querySelector(".h7") ||
    document.querySelector(".ADP") ||
    document.querySelector('[role="main"] .gs')
  );
}

function injectButton() {
  if (document.getElementById(BTN_ID)) return;

  const btn = document.createElement("button");
  btn.id = BTN_ID;
  btn.title = "ThreadAwareReply — generate a grounded reply";
  btn.innerHTML = `<img src="${chrome.runtime.getURL("icon48.png")}" width="20" height="20"> Generate Reply`;
  btn.addEventListener("click", onGenerate);
  document.body.appendChild(btn);
}

function removeButton() {
  document.getElementById(BTN_ID)?.remove();
}

function readThread() {
  const subject =
    document.querySelector("h2.hP")?.innerText ||
    document.querySelector(".ha h2")?.innerText ||
    "No subject";

  const messageEls = document.querySelectorAll(".gs");
  const messages = [];

  messageEls.forEach(el => {
    const senderEl = el.querySelector(".gD") || el.querySelector(".yP");
    const bodyEl   = el.querySelector(".a3s.aiL") || el.querySelector(".ii.gt div");
    if (!senderEl || !bodyEl) return;

    const senderName = senderEl.getAttribute("name") || senderEl.innerText.trim();
    const body = bodyEl.innerText.trim();
    if (body) messages.push({ senderName, body });
  });

  return { subject, messages };
}

async function onGenerate() {
  const btn = document.getElementById(BTN_ID);
  btn.disabled = true;
  btn.innerHTML = `<img src="${chrome.runtime.getURL("icon48.png")}" width="20" height="20"> Generating…`;

  const userName = await getUserName();
  const { subject, messages } = readThread();

  if (!messages.length) {
    showPanel("Could not read the email thread. Make sure a thread is open and fully loaded.");
    reset(btn);
    return;
  }

  const payload = {
    subject,
    messages: messages.map(m => ({
      sender_name: m.senderName,
      sender_role: userName && m.senderName === userName ? "USER" : "COUNTERPART",
      body: m.body,
    })),
  };

  try {
    const res = await fetch(`${API}/generate-reply`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`Server error ${res.status}`);
    const data = await res.json();
    showPanel(data.draft_reply, data);
  } catch (e) {
    showPanel(`Error: ${e.message}\n\nMake sure the backend is running:\n  cd backend && uvicorn main:app --reload`);
  }

  reset(btn);
}

function showPanel(reply, meta = null) {
  document.getElementById(PANEL_ID)?.remove();

  const panel = document.createElement("div");
  panel.id = PANEL_ID;

  let badge = "";
  if (meta) {
    const colour = meta.needs_human_review ? "#f59e0b" : "#22c55e";
    badge = `<span class="tar-badge" style="background:${colour}">
      ${meta.validation_status} &nbsp;·&nbsp; score ${meta.grounding_score}
    </span>`;
  }

  panel.innerHTML = `
    <div class="tar-header">
      <img src="${chrome.runtime.getURL("icon48.png")}" width="18" height="18">
      <span>ThreadAwareReply</span>
      ${badge}
      <button class="tar-close" id="tar-close">✕</button>
    </div>
    <textarea class="tar-reply" id="tar-reply">${reply}</textarea>
    <div class="tar-actions">
      <button class="tar-copy" id="tar-copy">Copy</button>
      <button class="tar-insert" id="tar-insert">Insert into reply</button>
    </div>
  `;

  document.body.appendChild(panel);

  document.getElementById("tar-close").onclick = () => panel.remove();
  document.getElementById("tar-copy").onclick = () => {
    navigator.clipboard.writeText(document.getElementById("tar-reply").value);
    document.getElementById("tar-copy").innerText = "Copied!";
  };
  document.getElementById("tar-insert").onclick = () => {
    const compose =
      document.querySelector('[g_editable="true"]') ||
      document.querySelector(".Am.Al.editable");
    if (compose) {
      compose.focus();
      compose.innerText = document.getElementById("tar-reply").value;
      panel.remove();
    } else {
      alert("Click Reply in Gmail first to open the compose box.");
    }
  };
}

function reset(btn) {
  btn.disabled = false;
  btn.innerHTML = `<img src="${chrome.runtime.getURL("icon48.png")}" width="20" height="20"> Generate Reply`;
}

// Show/hide button based on whether a thread is open
const observer = new MutationObserver(() => {
  if (isThreadOpen()) {
    injectButton();
  } else {
    removeButton();
    document.getElementById(PANEL_ID)?.remove();
  }
});

observer.observe(document.body, { childList: true, subtree: true });

if (isThreadOpen()) injectButton();
