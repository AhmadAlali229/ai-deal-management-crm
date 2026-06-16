const ragSessions = document.getElementById("ragSessions");
const ragMessages = document.getElementById("ragMessages");
const ragAskForm = document.getElementById("ragAskForm");
const ragQuestion = document.getElementById("ragQuestion");
const ragAskBtn = document.getElementById("ragAskBtn");
const ragClearBtn = document.getElementById("ragClearBtn");
const ragLimit = document.getElementById("ragLimit");
const ragError = document.getElementById("ragError");
const ragSuccess = document.getElementById("ragSuccess");
const newRagSessionBtn = document.getElementById("newRagSessionBtn");

let currentSessionId = null;

function getCsrfToken() {
    const metaToken = document.querySelector('meta[name="csrf-token"]');
    if (metaToken && metaToken.content) {
        return metaToken.content;
    }

    const cookie = document.cookie
        .split(";")
        .map((item) => item.trim())
        .find((item) => item.startsWith("csrftoken="));

    return cookie ? decodeURIComponent(cookie.split("=")[1]) : "";
}

function escapeHtml(value) {
    return String(value || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function clearMessages() {
    ragError.style.display = "none";
    ragSuccess.style.display = "none";
}

function showError(message) {
    ragError.textContent = message;
    ragError.style.display = "block";
    ragSuccess.style.display = "none";
}

function showSuccess(message) {
    ragSuccess.textContent = message;
    ragSuccess.style.display = "block";
    ragError.style.display = "none";
}

function formatSourceType(sourceType) {
    return String(sourceType || "")
        .replace("_", " ")
        .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function formatDate(value) {
    if (!value) {
        return "Not available";
    }

    const date = new Date(value);
    if (Number.isNaN(date.getTime())) {
        return "Not available";
    }

    return date.toLocaleString();
}

async function requestJson(url, options = {}) {
    const response = await fetch(url, {
        credentials: "same-origin",
        ...options
    });

    if (response.status === 401 || response.status === 403) {
        window.location.href = `/login/?next=${encodeURIComponent(window.location.pathname + window.location.search)}`;
        return null;
    }

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || data.warning || "Request failed.");
    }

    return data;
}

function getSelectedSourceTypes() {
    return Array.from(document.querySelectorAll('input[name="ragSourceType"]:checked'))
        .map((input) => input.value);
}

function renderSources(sources) {
    if (!sources || !sources.length) {
        return "";
    }

    return `
        <div class="rag-source-list">
            ${sources.map((source, index) => {
                const score = Math.round(Number(source.similarity || 0) * 100);
                const url = source.url || (source.metadata || {}).url;
                const openLink = url
                    ? `<a class="btn secondary" href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">Open</a>`
                    : "";

                return `
                    <article class="rag-source-card">
                        <div class="rag-source-header">
                            <div>
                                <strong>Source ${index + 1}: ${escapeHtml(source.title)}</strong>
                                <div class="rag-source-meta">
                                    <span class="pill blue">${escapeHtml(formatSourceType(source.source_type))}</span>
                                    <span class="pill gray">${score}%</span>
                                </div>
                            </div>
                        </div>
                        <p>${escapeHtml(source.preview || "")}</p>
                        ${openLink ? `<div class="rag-source-actions">${openLink}</div>` : ""}
                    </article>
                `;
            }).join("")}
        </div>
    `;
}

function renderMessage(message) {
    const label = message.role === "user" ? "You" : "Deal IQ";
    return `
        <article class="rag-message ${escapeHtml(message.role)}">
            <div class="rag-message-header">
                <strong>${escapeHtml(label)}</strong>
                <span class="helper-text">${escapeHtml(formatDate(message.created_at))}</span>
            </div>
            <p>${escapeHtml(message.content)}</p>
            ${message.role === "assistant" ? renderSources(message.sources || []) : ""}
        </article>
    `;
}

function renderEmptyChat() {
    ragMessages.innerHTML = `
        <div class="rag-empty">
            <h3>No question asked</h3>
            <p>Ask about clients, deals, proposals, meetings, or discovered leads.</p>
        </div>
    `;
}

function scrollChatToBottom() {
    ragMessages.scrollTop = ragMessages.scrollHeight;
}

function renderSessionList(sessions) {
    if (!sessions.length) {
        ragSessions.innerHTML = `<p class="empty-state">No saved sessions yet.</p>`;
        return;
    }

    ragSessions.innerHTML = sessions
        .map((session) => `
            <button class="rag-session-item${String(session.id) === String(currentSessionId) ? " active" : ""}" type="button" data-session-id="${session.id}">
                <strong>${escapeHtml(session.title)}</strong>
                <span>${escapeHtml(formatDate(session.updated_at))}</span>
            </button>
        `)
        .join("");
}

async function loadSessions() {
    const data = await requestJson("/api/v1/rag-chatbot/sessions/");
    if (!data) {
        return;
    }
    renderSessionList(data.sessions || []);
}

async function loadSession(sessionId) {
    const data = await requestJson(`/api/v1/rag-chatbot/sessions/${sessionId}/`);
    if (!data) {
        return;
    }

    currentSessionId = data.id;
    const messages = data.messages || [];
    ragMessages.innerHTML = messages.length
        ? messages.map(renderMessage).join("")
        : "";
    await loadSessions();
    scrollChatToBottom();
}

function appendLocalMessage(role, content) {
    const message = {
        role,
        content,
        created_at: new Date().toISOString(),
        sources: []
    };

    if (ragMessages.querySelector(".rag-empty")) {
        ragMessages.innerHTML = "";
    }

    ragMessages.insertAdjacentHTML("beforeend", renderMessage(message));
    scrollChatToBottom();
}

async function askQuestion(event) {
    event.preventDefault();
    clearMessages();

    const question = ragQuestion.value.trim();
    if (!question) {
        showError("Please enter a question.");
        return;
    }

    appendLocalMessage("user", question);
    ragAskBtn.disabled = true;
    ragAskBtn.textContent = "Asking...";

    try {
        const payload = {
            question,
            source_types: getSelectedSourceTypes(),
            limit: Number(ragLimit.value)
        };

        if (currentSessionId) {
            payload.session_id = currentSessionId;
        }

        const data = await requestJson("/api/v1/rag-chatbot/ask/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCsrfToken()
            },
            body: JSON.stringify(payload)
        });

        if (!data) {
            return;
        }

        currentSessionId = data.session_id;
        ragQuestion.value = "";
        await loadSession(currentSessionId);

        if (data.warning) {
            showError(data.warning);
        } else {
            showSuccess("Answer generated with retrieved Deal IQ sources.");
        }
    } catch (error) {
        showError(error.message || "RAG chatbot failed.");
    } finally {
        ragAskBtn.disabled = false;
        ragAskBtn.textContent = "Ask";
    }
}

function startNewSession() {
    currentSessionId = null;
    ragQuestion.value = "";
    clearMessages();
    renderEmptyChat();
    loadSessions().catch((error) => showError(error.message));
}

ragAskForm.addEventListener("submit", askQuestion);
ragClearBtn.addEventListener("click", () => {
    ragQuestion.value = "";
    clearMessages();
});
newRagSessionBtn.addEventListener("click", startNewSession);
ragSessions.addEventListener("click", (event) => {
    const button = event.target.closest("[data-session-id]");
    if (button) {
        loadSession(button.dataset.sessionId).catch((error) => showError(error.message));
    }
});

loadSessions().catch((error) => showError(error.message));
