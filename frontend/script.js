const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");
const messages = document.getElementById("messages");
const sendButton = document.getElementById("send-button");
const statusElement = document.getElementById("status");
const emptyState = document.getElementById("empty");
const presenceText = document.getElementById("presence-text");
const settingsButton = document.getElementById("settings-button");
const settingsPanel = document.getElementById("settings-panel");
const showThinking = document.getElementById("show-thinking");
 
// --- Identity (same logic as before) ---
function getOrCreate(key) {
    let value = localStorage.getItem(key);
    if (!value) {
        value = crypto.randomUUID();
        localStorage.setItem(key, value);
    }
    return value;
}
 
const userId = getOrCreate("user_id");
const conversationId = getOrCreate("conversation_id");
 
// --- Settings ---
showThinking.checked = localStorage.getItem("show_thinking") !== "false";
 
function applyThinkingSetting() {
    document.body.classList.toggle("hide-thinking", !showThinking.checked);
    localStorage.setItem("show_thinking", showThinking.checked);
}
 
showThinking.addEventListener("change", applyThinkingSetting);
applyThinkingSetting();
 
function setSettingsOpen(open) {
    settingsPanel.hidden = !open;
    settingsButton.setAttribute("aria-expanded", String(open));
}
 
settingsButton.addEventListener("click", () => setSettingsOpen(settingsPanel.hidden));
 
document.addEventListener("click", (event) => {
    if (!event.target.closest(".settings")) setSettingsOpen(false);
});
 
// --- Greeting ---
function greeting() {
    const hour = new Date().getHours();
    if (hour < 5) return "Still up?";
    if (hour < 12) return "Good morning!";
    if (hour < 18) return "Good afternoon!";
    return "Good evening!";
}
 
document.getElementById("greeting").textContent = greeting();
 
// --- Markdown (marked + DOMPurify from the CDN) ---
if (window.DOMPurify) {
    DOMPurify.addHook("afterSanitizeAttributes", (node) => {
        if (node.tagName === "A") {
            node.setAttribute("target", "_blank");
            node.setAttribute("rel", "noopener noreferrer");
        }
    });
}
 
function escapeHtml(text) {
    return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
 
// Model output is untrusted: it is always sanitized before it becomes HTML.
function renderMarkdown(text) {
    if (window.marked && window.DOMPurify) {
        return DOMPurify.sanitize(marked.parse(text, { gfm: true, breaks: true }));
    }
    return escapeHtml(text).replace(/\n/g, "<br>"); // fallback if the CDN is unreachable
}
 
// --- Rendering ---
function create(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text) element.textContent = text;
    return element;
}
 
function scrollToBottom() {
    messages.scrollTop = messages.scrollHeight;
}
 
function addUserMessage(text) {
    emptyState.hidden = true;
    messages.appendChild(create("div", "message user", text));
    scrollToBottom();
}
 
function addAssistantMessage() {
    const root = create("div", "message assistant streaming");
    const body = create("div", "body");
    const details = create("details", "thinking");
    const summary = create("summary", "", "Thinking…");
    const thinkingText = create("div", "thinking-text");
    const answer = create("div", "answer pending");
 
    let text = "";
    let renderQueued = false;
 
    function render() {
        renderQueued = false;
        answer.innerHTML = renderMarkdown(text);
        scrollToBottom();
    }
 
    details.hidden = true;
    details.append(summary, thinkingText);
    body.append(details, answer);
    root.append(create("div", "orb small"), body);
    messages.appendChild(root);
    scrollToBottom();
 
    return {
        root,
        hasAnswer: false,
        addThinking(chunk) {
            details.hidden = false;
            details.open = true;
            thinkingText.textContent += chunk;
            scrollToBottom();
        },
        addAnswer(chunk) {
            if (!this.hasAnswer) {
                this.hasAnswer = true;
                answer.classList.remove("pending");
                details.open = false;
                summary.textContent = "Thought process";
            }
            text += chunk;
            // re-render at most once per frame, not on every chunk
            if (!renderQueued) {
                renderQueued = true;
                requestAnimationFrame(render);
            }
        },
        finish() {
            answer.classList.remove("pending");
            root.classList.remove("streaming");
            if (text) render();
        },
    };
}
 
function setBusy(busy) {
    document.body.classList.toggle("busy", busy);
    presenceText.textContent = busy ? "Typing…" : "Online";
    sendButton.disabled = busy;
}
 
// --- Input: auto-growing textarea ---
function autosize() {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 180) + "px";
}
 
input.addEventListener("input", autosize);
 
input.addEventListener("keydown", (event) => {
    // Enter sends, Shift+Enter makes a new line.
    // On touch screens Enter always makes a new line (use the button to send).
    const touch = window.matchMedia("(pointer: coarse)").matches;
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing && !touch) {
        event.preventDefault();
        form.requestSubmit();
    }
});
 
document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
        input.value = chip.textContent;
        form.requestSubmit();
    });
});
 
// --- Streaming: reads NDJSON ({"type": ..., "content": ...} per line) ---
async function streamChat(message, onEvent) {
    const response = await fetch("/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            user_id: userId,
            conversation_id: conversationId,
            message: message,
        }),
    });
 
    if (!response.ok) {
        throw new Error(`Server error: ${response.status}`);
    }
 
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
 
    while (true) {
        const { done, value } = await reader.read();
        if (done) break;
 
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop(); // the last line may be incomplete
 
        for (const line of lines) {
            if (line.trim()) onEvent(JSON.parse(line));
        }
    }
}
 
form.addEventListener("submit", async (event) => {
    event.preventDefault();
 
    const message = input.value.trim();
    if (!message) return;
 
    addUserMessage(message);
    input.value = "";
    autosize();
    setBusy(true);
    statusElement.textContent = "";
 
    const reply = addAssistantMessage();
 
    try {
        await streamChat(message, (data) => {
            if (data.type === "thinking") reply.addThinking(data.content);
            if (data.type === "answer") reply.addAnswer(data.content);
        });
    } catch (error) {
        console.error(error);
        statusElement.textContent =
            "Couldn't get a reply. Check that the server and Ollama are running.";
        if (!reply.hasAnswer) reply.root.remove();
    } finally {
        reply.finish();
        setBusy(false);
        input.focus();
    }
});
 