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
const sidebar = document.getElementById("sidebar");
const scrim = document.getElementById("scrim");
const chatList = document.getElementById("chat-list");

// --- Identity ---
function getOrCreate(key) {
    let value = localStorage.getItem(key);
    if (!value) {
        value = crypto.randomUUID();
        localStorage.setItem(key, value);
    }
    return value;
}

const userId = getOrCreate("user_id");
let conversationId = getOrCreate("conversation_id"); // the chat that is open now
const userQuery = `user_id=${encodeURIComponent(userId)}`;

function setConversation(id) {
    conversationId = id;
    localStorage.setItem("conversation_id", id);
}

async function api(path, options) {
    const response = await fetch(path, options);
    if (!response.ok) {
        const error = new Error(`Server error: ${response.status}`);
        error.status = response.status;
        throw error;
    }
    return response.status === 204 ? null : response.json();
}

function isBusy() {
    return document.body.classList.contains("busy");
}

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

// --- Rendering messages ---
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

function clearMessages() {
    messages.querySelectorAll(".message").forEach((node) => node.remove());
    emptyState.hidden = false;
}

// --- Sidebar: chat list ---
let chats = [];

function setSidebar(open) {
    sidebar.classList.toggle("open", open);
    scrim.hidden = !open;
}

document.getElementById("sidebar-toggle").addEventListener("click", () => {
    setSidebar(!sidebar.classList.contains("open"));
});
scrim.addEventListener("click", () => setSidebar(false));

function renderChatList() {
    chatList.replaceChildren();

    if (chats.length === 0) {
        chatList.append(create("p", "chat-empty", "No chats yet"));
        return;
    }

    for (const chat of chats) {
        const active = chat.id === conversationId ? " active" : "";
        const item = create("div", "chat-item" + active);

        const open = create("button", "chat-open", chat.name || "New chat");
        open.type = "button";
        open.title = open.textContent;
        open.addEventListener("click", () => openChat(chat.id));

        const remove = create("button", "chat-delete", "✕");
        remove.type = "button";
        remove.setAttribute("aria-label", "Delete chat");
        remove.addEventListener("click", () => removeChat(chat.id));

        item.append(open, remove);
        chatList.append(item);
    }
}

async function refreshChats() {
    try {
        chats = await api(`/chats?${userQuery}`);
    } catch (error) {
        console.error(error);
        return;
    }
    renderChatList();
}

function renderHistory(history) {
    for (const message of history) {
        if (message.role === "user") {
            addUserMessage(message.content);
        } else if (message.content) {
            const reply = addAssistantMessage();
            reply.addAnswer(message.content);
            reply.finish();
        }
    }
}

async function openChat(id) {
    if (isBusy()) return; // don't switch while an answer is being written
    setConversation(id);
    clearMessages();
    setSidebar(false);
    statusElement.textContent = "";

    try {
        renderHistory(await api(`/chats/${id}/messages?${userQuery}`));
    } catch (error) {
        // 404 just means the chat has no messages yet (it is created on the first one)
        if (error.status !== 404) statusElement.textContent = "Couldn't load this chat.";
    }

    renderChatList();
    scrollToBottom();
}

function newChat() {
    if (isBusy()) return;
    setConversation(crypto.randomUUID());
    clearMessages();
    setSidebar(false);
    statusElement.textContent = "";
    renderChatList();
    input.focus();
}

async function removeChat(id) {
    if (isBusy()) return;
    if (!confirm("Delete this chat? This can't be undone.")) return;

    try {
        await api(`/chats/${id}?${userQuery}`, { method: "DELETE" });
    } catch (error) {
        console.error(error);
        statusElement.textContent = "Couldn't delete the chat.";
        return;
    }

    if (id === conversationId) newChat();
    await refreshChats();
}

document.getElementById("new-chat").addEventListener("click", newChat);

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
        refreshChats(); // a new chat appears in the list, the order may change
    }
});

// --- Start: load the list and the chat that was open last time ---
(async () => {
    await refreshChats();
    await openChat(conversationId);
})();