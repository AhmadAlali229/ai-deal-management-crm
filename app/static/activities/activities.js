/* ══════════════════════════════════════════════════════════════════════════
   Activities page JS  —  Pipedrive-inspired, Deal IQ
   ══════════════════════════════════════════════════════════════════════════ */

const API_BASE       = "/api/v1/activities/";
const TYPES_API_BASE = "/api/v1/activity-types/";

// ── DOM refs ────────────────────────────────────────────────────────────────

const openFormBtn     = document.getElementById("openFormBtn");
const emptyNewBtn     = document.getElementById("emptyNewBtn");
const activityModal   = document.getElementById("activityModal");
const closeModalBtn   = document.getElementById("closeModalBtn");
const cancelFormBtn   = document.getElementById("cancelFormBtn");
const activityForm    = document.getElementById("activityForm");
const submitFormBtn   = document.getElementById("submitFormBtn");
const modalTitle      = document.getElementById("modalTitle");
const formError       = document.getElementById("formError");
const editActivityId  = document.getElementById("editActivityId");

const fieldTitle        = document.getElementById("fieldTitle");
const fieldType         = document.getElementById("fieldType");       // hidden input
const typeSelector      = document.getElementById("typeSelector");
const typeLabelGroup    = document.getElementById("typeLabelGroup");
const fieldTypeLabel    = document.getElementById("fieldTypeLabel");
const fieldDueDate      = document.getElementById("fieldDueDate");
const fieldDuration     = document.getElementById("fieldDuration");
const fieldLinkedType   = document.getElementById("fieldLinkedType");
const fieldLinkedId     = document.getElementById("fieldLinkedId");
const extraContactGroup = document.getElementById("extraContactGroup");
const fieldExtraContact = document.getElementById("fieldExtraContact");
const fieldNote         = document.getElementById("fieldNote");
const fieldBusy         = document.getElementById("fieldBusy");
const fieldDescription  = document.getElementById("fieldDescription");
const fieldLocation     = document.getElementById("fieldLocation");
const fieldGuests       = document.getElementById("fieldGuests");

const filterType    = document.getElementById("filterType");
const filterStatus  = document.getElementById("filterStatus");
const filterFrom    = document.getElementById("filterFrom");
const filterTo      = document.getElementById("filterTo");
const applyFilters  = document.getElementById("applyFiltersBtn");
const clearFilters  = document.getElementById("clearFiltersBtn");

const bulkBar       = document.getElementById("bulkBar");
const bulkCount     = document.getElementById("bulkCount");
const bulkDoneBtn   = document.getElementById("bulkDoneBtn");
const bulkDeleteBtn = document.getElementById("bulkDeleteBtn");
const bulkCancelBtn = document.getElementById("bulkCancelBtn");
const selectAll     = document.getElementById("selectAll");
const activityRows  = document.getElementById("activityRows");
const actList       = document.getElementById("actList");
const loadingMsg    = document.getElementById("loadingMsg");
const emptyState    = document.getElementById("emptyState");
const activitiesError = document.getElementById("activitiesError");

// Stats
const statToday     = document.getElementById("statToday");
const statOverdue   = document.getElementById("statOverdue");
const statScheduled = document.getElementById("statScheduled");

// Linked object data from Django context
const DEALS_DATA    = window.DEALS_DATA    || [];
const CONTACTS_DATA = window.CONTACTS_DATA || [];
const CLIENTS_DATA  = window.CLIENTS_DATA  || [];

// Type config
const TYPE_LETTERS = {
    call: "C", meeting: "M", task: "✓",
    deadline: "!", email: "@", lunch: "L", custom: "★",
};

// ── Utilities ────────────────────────────────────────────────────────────────

function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.content : "";
}

async function apiFetch(url, options = {}) {
    const resp = await fetch(url, {
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": getCsrfToken(),
            ...(options.headers || {}),
        },
        ...options,
    });
    const data = await resp.json();
    return { ok: resp.ok, status: resp.status, data };
}

function escHtml(s) {
    if (!s) return "";
    return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

// ── Date formatting ──────────────────────────────────────────────────────────

function formatDueDate(dtStr) {
    if (!dtStr) return { label: "—", time: "", cls: "" };

    const d    = new Date(dtStr);
    const now  = new Date();
    const sod  = (dt) => new Date(dt.getFullYear(), dt.getMonth(), dt.getDate()).getTime();
    const dSod = sod(d);
    const nSod = sod(now);

    const timeStr = d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });

    let label, cls = "";
    if (dSod === nSod) {
        label = "Today";
        cls   = "today";
    } else if (dSod === nSod + 86400000) {
        label = "Tomorrow";
    } else if (dSod < nSod) {
        label = d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
        cls   = "overdue";
    } else {
        label = d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
    }
    return { label, time: timeStr, cls };
}

function isOverdue(dtStr, statusStr) {
    return statusStr === "scheduled" && new Date(dtStr) < new Date();
}

// ── Linked object label lookup ────────────────────────────────────────────────

const _dealMap    = Object.fromEntries(DEALS_DATA.map(d => [d.id, d.label]));
const _contactMap = Object.fromEntries(CONTACTS_DATA.map(c => [c.id, c.label]));
const _clientMap  = Object.fromEntries(CLIENTS_DATA.map(c => [c.id, c.label]));

function linkedLabel(linked_type, linked_id) {
    if (linked_type === "deal")         return _dealMap[linked_id]    || `Deal ${linked_id}`;
    if (linked_type === "contact")      return _contactMap[linked_id] || `Contact ${linked_id}`;
    if (linked_type === "organization") return _clientMap[linked_id]  || `Org ${linked_id}`;
    return `Lead ${linked_id}`;
}

function linkedTypeLabel(t) {
    const map = { deal: "Deal", contact: "Contact", organization: "Org", lead: "Lead" };
    return map[t] || t;
}

// ── Render activity rows ──────────────────────────────────────────────────────

function renderActivities(activities) {
    activityRows.innerHTML = "";
    emptyState.style.display = activities.length === 0 ? "flex" : "none";

    // Stats
    const now = new Date();
    let todayCount = 0, overdueCount = 0, scheduledCount = 0;
    activities.forEach(a => {
        if (a.status === "scheduled") {
            scheduledCount++;
            const d = new Date(a.due_date);
            const sod = (dt) => new Date(dt.getFullYear(), dt.getMonth(), dt.getDate()).getTime();
            if (sod(d) === sod(now)) todayCount++;
            if (d < now) overdueCount++;
        }
    });
    statToday.innerHTML     = `<strong>${todayCount}</strong> today`;
    statOverdue.innerHTML   = `<strong>${overdueCount}</strong> overdue`;
    statScheduled.innerHTML = `<strong>${scheduledCount}</strong> scheduled`;

    activities.forEach(a => {
        const due     = formatDueDate(a.due_date);
        const overdue = isOverdue(a.due_date, a.status);
        const rowCls  = [
            "act-row",
            a.status === "done"      ? "act-done"      : "",
            a.status === "cancelled" ? "act-cancelled"  : "",
            overdue                  ? "act-overdue"   : "",
        ].filter(Boolean).join(" ");

        const typeLetter = TYPE_LETTERS[a.type] || (a.type_label ? a.type_label[0].toUpperCase() : "?");

        // Build link chips
        const chips = (a.links || [])
            .map(l => `<span class="act-link-chip" title="${escHtml(linkedLabel(l.linked_type, l.linked_id))}">${linkedTypeLabel(l.linked_type)} · ${escHtml(linkedLabel(l.linked_type, l.linked_id))}</span>`)
            .join("");

        const ownerInitials = (a.owner_username || "?").slice(0, 2).toUpperCase();

        const statusLabel = a.status.charAt(0).toUpperCase() + a.status.slice(1);

        const doneBtn = a.status !== "done"
            ? `<button class="act-btn done-btn"   data-id="${a.id}" title="Mark done">✓</button>`
            : "";

        const row = document.createElement("div");
        row.className = rowCls;
        row.dataset.id = a.id;
        row.innerHTML = `
            <div class="col-check">
                <input type="checkbox" class="row-check" value="${a.id}">
            </div>
            <div class="col-icon">
                <div class="act-type-icon ${escHtml(a.type)}" title="${escHtml(a.type_label || a.type)}">${typeLetter}</div>
            </div>
            <div class="col-main act-body">
                <div class="act-title">${escHtml(a.title)}</div>
                <div class="act-links">${chips || '<span class="act-link-chip">—</span>'}</div>
            </div>
            <div class="col-date act-date ${due.cls}">
                <span class="act-date-main">${due.label}</span>
                <span class="act-date-time">${due.time}</span>
            </div>
            <div class="col-owner act-owner" title="${escHtml(a.owner_username || '—')}">${ownerInitials}</div>
            <div class="col-status act-status">
                <span class="act-status-dot ${a.status}"></span>
                <span class="act-status-label ${a.status}">${statusLabel}</span>
            </div>
            <div class="col-actions act-actions">
                ${doneBtn}
                <button class="act-btn edit-btn"   data-id="${a.id}" title="Edit">✎</button>
                <button class="act-btn delete-btn" data-id="${a.id}" title="Delete">✕</button>
            </div>
        `;
        activityRows.appendChild(row);
    });

    attachRowListeners();
    updateBulkBar();
}

// ── Row action listeners ──────────────────────────────────────────────────────

function attachRowListeners() {
    activityRows.querySelectorAll(".done-btn").forEach(btn =>
        btn.addEventListener("click", () => markDone(btn.dataset.id))
    );
    activityRows.querySelectorAll(".edit-btn").forEach(btn =>
        btn.addEventListener("click", () => openEdit(btn.dataset.id))
    );
    activityRows.querySelectorAll(".delete-btn").forEach(btn =>
        btn.addEventListener("click", () => deleteActivity(btn.dataset.id))
    );
    activityRows.querySelectorAll(".row-check").forEach(cb =>
        cb.addEventListener("change", updateBulkBar)
    );
}

// ── Load activities ───────────────────────────────────────────────────────────

async function loadActivities() {
    loadingMsg.style.display  = "flex";
    actList.style.display     = "none";
    activitiesError.style.display = "none";

    const params = new URLSearchParams();
    if (filterType.value)   params.set("type",         filterType.value);
    if (filterStatus.value) params.set("status",       filterStatus.value);
    if (filterFrom.value)   params.set("due_date_from", new Date(filterFrom.value).toISOString());
    if (filterTo.value)     params.set("due_date_to",   new Date(filterTo.value + "T23:59:59").toISOString());

    const { ok, data } = await apiFetch(`${API_BASE}?${params}`);

    loadingMsg.style.display = "none";

    if (!ok) {
        activitiesError.textContent = data.message || "Failed to load activities.";
        activitiesError.style.display = "block";
        return;
    }

    actList.style.display = "block";
    renderActivities(data.activities || []);
}

// ── API actions ───────────────────────────────────────────────────────────────

async function markDone(id) {
    const { ok, data } = await apiFetch(`${API_BASE}${id}/done/`, { method: "PATCH" });
    if (!ok) { showToast(data.message || "Failed to mark as done.", "error"); return; }
    loadActivities();
}

async function deleteActivity(id) {
    if (!confirm("Delete this activity? This cannot be undone.")) return;
    const { ok, data } = await apiFetch(`${API_BASE}${id}/`, { method: "DELETE" });
    if (!ok) { showToast(data.message || "Failed to delete.", "error"); return; }
    loadActivities();
}

async function openEdit(id) {
    const { ok, data } = await apiFetch(`${API_BASE}${id}/`);
    if (!ok) { showToast("Failed to load activity.", "error"); return; }
    const a = data.activity;

    openModal(true);
    editActivityId.value     = a.id;
    fieldTitle.value         = a.title || "";
    setActiveType(a.type || "call");
    fieldTypeLabel.value     = a.type_label || "";
    typeLabelGroup.style.display = a.type === "custom" ? "block" : "none";

    if (a.due_date) {
        const dt = new Date(a.due_date);
        fieldDueDate.value = dt.toISOString().slice(0, 16);
    }
    fieldDuration.value    = a.duration_minutes || 30;
    fieldBusy.checked      = !!a.is_busy;
    fieldNote.value        = a.note || "";
    fieldDescription.value = a.description || "";
    fieldLocation.value    = a.location || "";

    const primaryLink = (a.links || []).find(l => l.linked_type !== "organization");
    if (primaryLink) {
        fieldLinkedType.value = primaryLink.linked_type;
        populateLinkedIdOptions(primaryLink.linked_type);
        fieldLinkedId.value = primaryLink.linked_id;
    }
    extraContactGroup.style.display = fieldLinkedType.value === "deal" ? "block" : "none";

    fieldGuests.value = (a.guests || []).map(g => g.email).join(", ");
}

// ── Type selector ─────────────────────────────────────────────────────────────

function setActiveType(type) {
    typeSelector.querySelectorAll(".type-opt").forEach(btn => {
        btn.classList.toggle("active", btn.dataset.type === type);
    });
    fieldType.value = type;
    typeLabelGroup.style.display = type === "custom" ? "block" : "none";
}

typeSelector.querySelectorAll(".type-opt").forEach(btn => {
    btn.addEventListener("click", () => setActiveType(btn.dataset.type));
});

// ── Linked object selector ────────────────────────────────────────────────────

function populateLinkedIdOptions(linkedType) {
    fieldLinkedId.innerHTML = '<option value="">— choose —</option>';
    let items = [];
    if (linkedType === "deal")         items = DEALS_DATA;
    else if (linkedType === "contact") items = CONTACTS_DATA;
    else if (linkedType === "organization") items = CLIENTS_DATA;

    if (linkedType === "lead") {
        fieldLinkedId.insertAdjacentHTML(
            "beforeend",
            `<option value="" disabled>Enter lead ID manually in URL filter</option>`
        );
    } else {
        items.forEach(item => {
            const opt = document.createElement("option");
            opt.value       = item.id;
            opt.textContent = item.label;
            fieldLinkedId.appendChild(opt);
        });
    }

    extraContactGroup.style.display = linkedType === "deal" ? "block" : "none";
}

fieldLinkedType.addEventListener("change", () => populateLinkedIdOptions(fieldLinkedType.value));

// ── Modal open / close ────────────────────────────────────────────────────────

function openModal(editMode = false) {
    modalTitle.textContent = editMode ? "Edit Activity" : "New Activity";
    hideFormError();
    if (!editMode) {
        activityForm.reset();
        editActivityId.value = "";
        setActiveType("call");
        typeLabelGroup.style.display    = "none";
        extraContactGroup.style.display = "none";
        populateLinkedIdOptions("deal");

        // Default due date = now + 1 hour
        const d = new Date(Date.now() + 3600000);
        fieldDueDate.value = d.toISOString().slice(0, 16);
    }
    activityModal.style.display = "flex";
    setTimeout(() => fieldTitle.focus(), 80);
}

function closeModal() {
    activityModal.style.display = "none";
}

function showFormError(msg) {
    formError.textContent       = typeof msg === "object" ? JSON.stringify(msg) : msg;
    formError.style.display     = "block";
    formError.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function hideFormError() {
    formError.style.display = "none";
}

openFormBtn.addEventListener("click", () => openModal(false));
if (emptyNewBtn) emptyNewBtn.addEventListener("click", () => openModal(false));
closeModalBtn.addEventListener("click", closeModal);
cancelFormBtn.addEventListener("click", closeModal);
activityModal.addEventListener("click", e => { if (e.target === activityModal) closeModal(); });
document.addEventListener("keydown", e => { if (e.key === "Escape") closeModal(); });

// ── Form submit ───────────────────────────────────────────────────────────────

activityForm.addEventListener("submit", async e => {
    e.preventDefault();
    hideFormError();

    const title      = fieldTitle.value.trim();
    const linkedType = fieldLinkedType.value;
    const linkedId   = parseInt(fieldLinkedId.value, 10);

    if (!title)              { showFormError("Title is required."); return; }
    if (!fieldDueDate.value) { showFormError("Date & time is required."); return; }
    if (!linkedType || !linkedId) { showFormError("Please select what this activity is linked to."); return; }

    const guestRaw = fieldGuests.value.trim();
    const guests   = guestRaw
        ? guestRaw.split(",").map(e => ({ email: e.trim() })).filter(g => g.email)
        : [];

    const payload = {
        title,
        type:             fieldType.value,
        type_label:       fieldTypeLabel.value.trim() || null,
        status:           "scheduled",
        due_date:         new Date(fieldDueDate.value).toISOString(),
        duration_minutes: parseInt(fieldDuration.value, 10) || 30,
        is_busy:          fieldBusy.checked,
        note:             fieldNote.value.trim() || null,
        description:      fieldDescription.value.trim() || null,
        location:         fieldLocation.value.trim() || null,
        linked_type:      linkedType,
        linked_id:        linkedId,
        guests,
    };

    const extraContact = parseInt(fieldExtraContact.value, 10);
    if (linkedType === "deal" && extraContact) {
        payload.extra_linked_type = "contact";
        payload.extra_linked_id   = extraContact;
    }

    const id     = editActivityId.value;
    const url    = id ? `${API_BASE}${id}/` : API_BASE;
    const method = id ? "PUT" : "POST";

    submitFormBtn.disabled    = true;
    submitFormBtn.textContent = "Saving…";

    const { ok, data } = await apiFetch(url, { method, body: JSON.stringify(payload) });

    submitFormBtn.disabled    = false;
    submitFormBtn.textContent = "Save Activity";

    if (!ok) { showFormError(data.message || "Failed to save activity."); return; }

    closeModal();
    loadActivities();
    showToast(id ? "Activity updated." : "Activity created.", "success");
});

// ── Bulk operations ───────────────────────────────────────────────────────────

function getSelectedIds() {
    return Array.from(activityRows.querySelectorAll(".row-check:checked")).map(cb => cb.value);
}

function updateBulkBar() {
    const ids = getSelectedIds();
    if (ids.length > 0) {
        bulkBar.style.display = "flex";
        bulkCount.textContent = `${ids.length} selected`;
    } else {
        bulkBar.style.display = "none";
    }
    // Sync header checkbox
    const all = activityRows.querySelectorAll(".row-check");
    if (all.length > 0) {
        selectAll.indeterminate = ids.length > 0 && ids.length < all.length;
        selectAll.checked       = ids.length === all.length;
    }
}

selectAll.addEventListener("change", () => {
    activityRows.querySelectorAll(".row-check").forEach(cb => {
        cb.checked = selectAll.checked;
    });
    updateBulkBar();
});

bulkDoneBtn.addEventListener("click", async () => {
    const ids = getSelectedIds();
    await Promise.all(ids.map(id => apiFetch(`${API_BASE}${id}/done/`, { method: "PATCH" })));
    loadActivities();
});

bulkDeleteBtn.addEventListener("click", async () => {
    const ids = getSelectedIds();
    if (!confirm(`Delete ${ids.length} activit${ids.length === 1 ? "y" : "ies"}? This cannot be undone.`)) return;
    await Promise.all(ids.map(id => apiFetch(`${API_BASE}${id}/`, { method: "DELETE" })));
    loadActivities();
});

bulkCancelBtn.addEventListener("click", () => {
    activityRows.querySelectorAll(".row-check").forEach(cb => (cb.checked = false));
    selectAll.checked = false;
    updateBulkBar();
});

// ── Filters ───────────────────────────────────────────────────────────────────

applyFilters.addEventListener("click", loadActivities);

clearFilters.addEventListener("click", () => {
    filterType.value   = "";
    filterStatus.value = "";
    filterFrom.value   = "";
    filterTo.value     = "";
    loadActivities();
});

// ── Toast notifications ───────────────────────────────────────────────────────

function showToast(msg, type = "success") {
    const t = document.createElement("div");
    t.className = `act-toast act-toast-${type}`;
    t.textContent = msg;
    document.body.appendChild(t);
    requestAnimationFrame(() => t.classList.add("act-toast-show"));
    setTimeout(() => {
        t.classList.remove("act-toast-show");
        setTimeout(() => t.remove(), 300);
    }, 2800);
}

// Inject toast CSS once
(function injectToastCSS() {
    if (document.getElementById("act-toast-style")) return;
    const s = document.createElement("style");
    s.id = "act-toast-style";
    s.textContent = `
        .act-toast {
            position: fixed; bottom: 24px; right: 24px; z-index: 9999;
            padding: 11px 18px; border-radius: 10px; font-size: 13px;
            font-weight: 700; box-shadow: 0 8px 24px rgba(0,0,0,0.14);
            transform: translateY(12px); opacity: 0;
            transition: transform 0.22s ease, opacity 0.22s ease;
            font-family: inherit;
        }
        .act-toast-show { transform: translateY(0); opacity: 1; }
        .act-toast-success { background: #1a7a55; color: #fff; }
        .act-toast-error   { background: #a83226; color: #fff; }
    `;
    document.head.appendChild(s);
})();

// ── Init ──────────────────────────────────────────────────────────────────────

populateLinkedIdOptions("deal");
loadActivities();
