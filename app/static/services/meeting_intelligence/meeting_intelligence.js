const meetingPage = document.getElementById("meetingIntelligencePage");
const meetingUploadForm = document.getElementById("meetingUploadForm");
const meetingClient = document.getElementById("meetingClient");
const meetingDeal = document.getElementById("meetingDeal");
const meetingRecording = document.getElementById("meetingRecording");
const uploadMeetingBtn = document.getElementById("uploadMeetingBtn");
const clearMeetingBtn = document.getElementById("clearMeetingBtn");
const refreshMeetingsBtn = document.getElementById("refreshMeetingsBtn");
const meetingError = document.getElementById("meetingError");
const meetingSuccess = document.getElementById("meetingSuccess");
const meetingHistory = document.getElementById("meetingHistory");
const meetingDetail = document.getElementById("meetingDetail");

let selectedMeetingId = meetingPage ? meetingPage.dataset.selectedMeetingId : "";
let activePoll = null;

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

function showError(message) {
    meetingError.textContent = message;
    meetingError.style.display = "block";
    meetingSuccess.style.display = "none";
}

function showSuccess(message) {
    meetingSuccess.textContent = message;
    meetingSuccess.style.display = "block";
    meetingError.style.display = "none";
}

function clearMessages() {
    meetingError.style.display = "none";
    meetingSuccess.style.display = "none";
}

function formatDate(value) {
    if (!value) {
        return "Not set";
    }

    const date = new Date(value);
    if (Number.isNaN(date.getTime())) {
        return "Not set";
    }

    return date.toLocaleString();
}

function errorMessageFromData(data, fallback) {
    if (!data) {
        return fallback;
    }

    if (data.detail) {
        return data.detail;
    }

    if (typeof data === "object") {
        return Object.entries(data)
            .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(" ") : value}`)
            .join(" ");
    }

    return fallback;
}

async function requestJson(url, options = {}) {
    const response = await fetch(url, {
        credentials: "same-origin",
        ...options
    });

    if (response.status === 403 || response.status === 401) {
        window.location.href = `/login/?next=${encodeURIComponent(window.location.pathname + window.location.search)}`;
        return null;
    }

    const data = await response.json();

    if (!response.ok) {
        throw new Error(errorMessageFromData(data, `Request failed with status ${response.status}`));
    }

    return data;
}

function updateDealOptions() {
    const clientId = meetingClient.value;
    Array.from(meetingDeal.options).forEach((option) => {
        if (!option.value) {
            option.hidden = false;
            return;
        }
        option.hidden = Boolean(clientId) && option.dataset.clientId !== clientId;
    });

    const selectedOption = meetingDeal.options[meetingDeal.selectedIndex];
    if (selectedOption && selectedOption.hidden) {
        meetingDeal.value = "";
    }
}

function renderHistory(meetings) {
    if (!meetings.length) {
        meetingHistory.innerHTML = `<p class="empty-state">No saved meetings yet.</p>`;
        return;
    }

    meetingHistory.innerHTML = meetings
        .map((meeting) => `
            <button class="meeting-history-item${String(meeting.id) === String(selectedMeetingId) ? " active" : ""}" type="button" data-meeting-id="${meeting.id}">
                <strong>${escapeHtml(meeting.title)}</strong>
                <span>${escapeHtml(meeting.client_name)}${meeting.deal_name ? ` / ${escapeHtml(meeting.deal_name)}` : ""}</span>
                <small class="pill ${escapeHtml(meeting.processing_status)}">${escapeHtml(meeting.processing_status)}</small>
            </button>
        `)
        .join("");
}

async function loadMeetings() {
    const data = await requestJson("/api/v1/meeting-intelligence/");
    if (!data) {
        return;
    }
    renderHistory(data.meetings || []);
}

function renderTextBlock(title, value, full = false) {
    return `
        <section class="meeting-detail-section${full ? " full" : ""}">
            <h4>${escapeHtml(title)}</h4>
            <p>${escapeHtml(value || "Not generated yet.")}</p>
        </section>
    `;
}

function renderNotes(notes) {
    if (!notes || !notes.length) {
        return `<p>No structured AI notes yet.</p>`;
    }

    return `
        <div class="meeting-note-list">
            ${notes.map((note) => `
                <div class="meeting-note">
                    <strong>${escapeHtml(note.note_type_display || note.note_type)}</strong>
                    <p>${escapeHtml(note.content)}</p>
                </div>
            `).join("")}
        </div>
    `;
}

function noteContent(notes, noteType) {
    const note = (notes || []).find((item) => item.note_type === noteType);
    return note ? note.content : "";
}

function renderDetail(meeting) {
    const recordingLink = meeting.recording_url
        ? `<a class="btn secondary" href="${escapeHtml(meeting.recording_url)}" target="_blank" rel="noopener noreferrer">Open Recording</a>`
        : "";
    const failedMessage = meeting.processing_error
        ? `<div class="error-message" style="display: block;">${escapeHtml(meeting.processing_error)}</div>`
        : "";

    meetingDetail.innerHTML = `
        <div class="meeting-detail-header">
            <div>
                <h3 class="section-title">${escapeHtml(meeting.title)}</h3>
                <div class="meeting-meta">
                    <span class="pill blue">${escapeHtml(meeting.client_name)}</span>
                    ${meeting.deal_name ? `<span class="pill gray">${escapeHtml(meeting.deal_name)}</span>` : ""}
                    <span class="pill ${escapeHtml(meeting.processing_status)}">${escapeHtml(meeting.processing_status)}</span>
                    <span class="pill gray">${escapeHtml(formatDate(meeting.scheduled_at || meeting.created_at))}</span>
                </div>
            </div>
            ${recordingLink}
        </div>
        ${failedMessage}
        <div class="meeting-detail-grid">
            ${renderTextBlock("Post-Meeting Summary", meeting.post_meeting_summary)}
            ${renderTextBlock("Action Items", meeting.action_items)}
            ${renderTextBlock("Risks", noteContent(meeting.ai_notes, "risks"))}
            ${renderTextBlock("Opportunities", noteContent(meeting.ai_notes, "opportunities"))}
            ${renderTextBlock("Client Context", meeting.client_context_summary)}
            ${renderTextBlock("Follow-Up Email Draft", meeting.follow_up_email_draft)}
            <section class="meeting-detail-section full">
                <h4>AI Notes</h4>
                ${renderNotes(meeting.ai_notes)}
            </section>
            ${renderTextBlock("Transcript", meeting.transcript, true)}
        </div>
    `;
}

async function loadMeetingDetail(meetingId) {
    selectedMeetingId = String(meetingId);
    const meeting = await requestJson(`/api/v1/meeting-intelligence/${meetingId}/`);
    if (!meeting) {
        return;
    }

    renderDetail(meeting);
    await loadMeetings();

    if (["uploaded", "processing"].includes(meeting.processing_status)) {
        pollMeetingStatus(meeting.id);
    }
}

async function pollMeetingStatus(meetingId) {
    if (activePoll) {
        window.clearInterval(activePoll);
    }

    activePoll = window.setInterval(async () => {
        try {
            const statusData = await requestJson(`/api/v1/meeting-intelligence/${meetingId}/status/`);
            if (!statusData) {
                window.clearInterval(activePoll);
                return;
            }

            if (!["uploaded", "processing"].includes(statusData.processing_status)) {
                window.clearInterval(activePoll);
                activePoll = null;
                await loadMeetingDetail(meetingId);
                if (statusData.processing_status === "completed") {
                    showSuccess("Meeting processing completed.");
                } else {
                    showError(statusData.processing_error || "Meeting processing failed.");
                }
            }
        } catch (error) {
            window.clearInterval(activePoll);
            activePoll = null;
            showError(error.message || "Could not check meeting status.");
        }
    }, 3000);
}

async function uploadMeeting(event) {
    event.preventDefault();
    clearMessages();

    if (!meetingRecording.files.length) {
        showError("Please choose a recording file.");
        return;
    }

    uploadMeetingBtn.disabled = true;
    uploadMeetingBtn.textContent = "Uploading...";

    try {
        const formData = new FormData(meetingUploadForm);
        if (!formData.get("deal_id")) {
            formData.delete("deal_id");
        }
        if (!formData.get("scheduled_at")) {
            formData.delete("scheduled_at");
        }

        const data = await requestJson("/api/v1/meeting-intelligence/upload/", {
            method: "POST",
            headers: {
                "X-CSRFToken": getCsrfToken()
            },
            body: formData
        });

        if (!data) {
            return;
        }

        meetingUploadForm.reset();
        updateDealOptions();
        showSuccess(data.message || "Meeting uploaded.");
        await loadMeetings();
        await loadMeetingDetail(data.meeting_id);
        pollMeetingStatus(data.meeting_id);
    } catch (error) {
        showError(error.message || "Meeting upload failed.");
    } finally {
        uploadMeetingBtn.disabled = false;
        uploadMeetingBtn.textContent = "Upload & Process";
    }
}

function clearUploadForm() {
    meetingUploadForm.reset();
    updateDealOptions();
    clearMessages();
}

meetingClient.addEventListener("change", updateDealOptions);
meetingUploadForm.addEventListener("submit", uploadMeeting);
clearMeetingBtn.addEventListener("click", clearUploadForm);
refreshMeetingsBtn.addEventListener("click", () => loadMeetings().catch((error) => showError(error.message)));

meetingHistory.addEventListener("click", (event) => {
    const button = event.target.closest("[data-meeting-id]");
    if (button) {
        loadMeetingDetail(button.dataset.meetingId).catch((error) => showError(error.message));
    }
});

updateDealOptions();
loadMeetings().catch((error) => showError(error.message));

if (selectedMeetingId) {
    loadMeetingDetail(selectedMeetingId).catch((error) => showError(error.message));
}
