const SCAN_URL = "/api/v1/business-card/scan/";
const SAVE_URL = "/api/v1/business-card/save/";

const form        = document.getElementById("bcForm");
const dropZone    = document.getElementById("bcDropZone");
const browseLink  = document.getElementById("bcBrowseLink");
const fileInput   = document.getElementById("bcFile");
const previewWrap = document.getElementById("bcPreviewWrap");
const previewImg  = document.getElementById("bcPreviewImg");
const fileName    = document.getElementById("bcFileName");
const clearBtn    = document.getElementById("bcClearFile");
const scanBtn     = document.getElementById("bcScanBtn");
const btnLabel    = document.getElementById("bcBtnLabel");
const resetBtn    = document.getElementById("bcResetBtn");
const errorBox    = document.getElementById("bcError");

const emptyState    = document.getElementById("bcEmptyState");
const contactResult = document.getElementById("bcContactResult");
const avatarEl      = document.getElementById("bcAvatarEl");
const contactName   = document.getElementById("bcContactName");
const contactTitle  = document.getElementById("bcContactTitle");
const fieldsEl      = document.getElementById("bcFields");

const modeTabs         = document.querySelectorAll(".bc-mode-tab");
const modeExisting     = document.getElementById("bcModeExisting");
const modeNew          = document.getElementById("bcModeNew");
const clientSelect     = document.getElementById("bcClientSelect");
const saveExistingBtn  = document.getElementById("bcSaveExistingBtn");
const newCompanyInput  = document.getElementById("bcNewCompany");
const saveNewBtn       = document.getElementById("bcSaveNewBtn");
const saveSection      = document.getElementById("bcSaveSection");
const saveError        = document.getElementById("bcSaveError");

const rawToggle = document.getElementById("bcRawToggle");
const rawPre    = document.getElementById("bcRawPre");

let currentExtracted = null;
let currentMode      = "existing";

// ── File handling ──────────────────────────────────────────────────────────

browseLink.addEventListener("click", () => fileInput.click());
dropZone.addEventListener("click", (e) => {
    if (e.target !== browseLink) fileInput.click();
});

fileInput.addEventListener("change", () => {
    if (fileInput.files.length) showPreview(fileInput.files[0]);
});

dropZone.addEventListener("dragover",  (e) => { e.preventDefault(); dropZone.classList.add("dragover"); });
dropZone.addEventListener("dragleave", ()  => dropZone.classList.remove("dragover"));
dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    const file = e.dataTransfer.files[0];
    if (file) { fileInput.files = e.dataTransfer.files; showPreview(file); }
});

function showPreview(file) {
    const reader = new FileReader();
    reader.onload = (e) => {
        previewImg.src       = e.target.result;
        fileName.textContent = file.name;
        dropZone.style.display    = "none";
        previewWrap.style.display = "block";
        scanBtn.disabled = false;
    };
    reader.readAsDataURL(file);
}

clearBtn.addEventListener("click", clearFile);

function clearFile() {
    fileInput.value = "";
    previewImg.src  = "";
    previewWrap.style.display = "none";
    dropZone.style.display    = "block";
    scanBtn.disabled           = true;
    errorBox.style.display     = "none";
}

// ── Reset ──────────────────────────────────────────────────────────────────

resetBtn.addEventListener("click", () => {
    form.reset();
    clearFile();
    currentExtracted = null;
    showEmpty();
});

// ── Step 1: Extract ────────────────────────────────────────────────────────

form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errorBox.style.display = "none";

    const csrfToken = document.querySelector('meta[name="csrf-token"]').content;
    setScanLoading(true);

    try {
        const res  = await fetch(SCAN_URL, {
            method: "POST",
            headers: { "X-CSRFToken": csrfToken },
            body: new FormData(form),
        });
        const data = await res.json();

        if (res.ok && data.status === "success") {
            currentExtracted = data.extracted;
            renderContactPreview(data.extracted);
        } else {
            errorBox.textContent   = data.message || "Extraction failed. Please try again.";
            errorBox.style.display = "block";
            showEmpty();
        }
    } catch {
        errorBox.textContent   = "Network error — could not reach the server.";
        errorBox.style.display = "block";
        showEmpty();
    } finally {
        setScanLoading(false);
    }
});

function setScanLoading(on) {
    scanBtn.disabled   = on;
    btnLabel.innerHTML = on
        ? '<span class="bc-spinner"></span>Extracting…'
        : "Extract Info";
}

// ── Mode tabs ──────────────────────────────────────────────────────────────

modeTabs.forEach((tab) => {
    tab.addEventListener("click", () => {
        modeTabs.forEach((t) => t.classList.remove("active"));
        tab.classList.add("active");
        currentMode = tab.dataset.mode;

        modeExisting.style.display = currentMode === "existing" ? "block" : "none";
        modeNew.style.display      = currentMode === "new"      ? "block" : "none";
        saveError.style.display    = "none";
    });
});

// ── Existing client: enable save when selection is made ────────────────────

clientSelect.addEventListener("change", () => {
    saveExistingBtn.disabled   = !clientSelect.value;
    saveError.style.display    = "none";
});

// ── Step 2a: Save to existing client ──────────────────────────────────────

saveExistingBtn.addEventListener("click", () => {
    if (!currentExtracted || !clientSelect.value) return;
    doSave({ mode: "existing", client_id: clientSelect.value, extracted: currentExtracted });
});

// ── Step 2b: Save as new company ──────────────────────────────────────────

saveNewBtn.addEventListener("click", () => {
    const name = newCompanyInput.value.trim();
    if (!name) {
        saveError.textContent   = "Please enter a company name.";
        saveError.style.display = "block";
        return;
    }
    if (!currentExtracted) return;
    doSave({ mode: "new", company_name: name, extracted: currentExtracted });
});

// ── Shared save logic ──────────────────────────────────────────────────────

async function doSave(payload) {
    saveError.style.display  = "none";
    const btn = currentMode === "new" ? saveNewBtn : saveExistingBtn;
    const originalText = btn.textContent;
    btn.disabled     = true;
    btn.textContent  = "Saving…";

    const csrfToken = document.querySelector('meta[name="csrf-token"]').content;

    try {
        const res  = await fetch(SAVE_URL, {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
            body: JSON.stringify(payload),
        });
        const data = await res.json();

        if (res.ok && data.status === "success") {
            showSavedConfirmation(data.contact.client_name, data.client_created);
        } else {
            saveError.textContent   = data.message || "Could not save contact.";
            saveError.style.display = "block";
            btn.disabled    = false;
            btn.textContent = originalText;
        }
    } catch {
        saveError.textContent   = "Network error — could not save.";
        saveError.style.display = "block";
        btn.disabled    = false;
        btn.textContent = originalText;
    }
}

function showSavedConfirmation(clientName, wasCreated) {
    const note = wasCreated
        ? `New company <strong>${escHtml(clientName)}</strong> created and contact saved.`
        : `Contact saved to <strong>${escHtml(clientName)}</strong>.`;
    saveSection.innerHTML = `
        <div class="bc-saved-confirmation">
            <span class="pill active">Saved</span>
            ${note}
        </div>`;
}

// ── Render extracted result ────────────────────────────────────────────────

function showEmpty() {
    emptyState.style.display    = "flex";
    contactResult.style.display = "none";
}

function renderContactPreview(ex) {
    const initials = (ex.full_name || "?")
        .split(" ").slice(0, 2).map((w) => w[0]).join("").toUpperCase();
    avatarEl.textContent     = initials;
    contactName.textContent  = ex.full_name || "Unknown";
    contactTitle.textContent = ex.job_title || "";

    const fields = [
        { label: "Company",  value: ex.company_name, link: false },
        { label: "Email",    value: ex.email,         link: "mailto:" },
        { label: "Phone",    value: ex.phone,         link: "tel:" },
        { label: "Website",  value: ex.website,       link: "" },
        { label: "LinkedIn", value: ex.linkedin,      link: "" },
        { label: "Address",  value: ex.address,       link: false },
    ];

    fieldsEl.innerHTML = fields.map(({ label, value, link }) => {
        let valueHtml;
        if (!value) {
            valueHtml = `<span class="bc-field-value is-null">Not found</span>`;
        } else if (link === false) {
            valueHtml = `<span class="bc-field-value">${escHtml(value)}</span>`;
        } else if (link) {
            valueHtml = `<span class="bc-field-value"><a href="${escAttr(link + value)}" target="_blank" rel="noopener">${escHtml(value)}</a></span>`;
        } else {
            const href = value.startsWith("http") ? value : "https://" + value;
            valueHtml = `<span class="bc-field-value"><a href="${escAttr(href)}" target="_blank" rel="noopener">${escHtml(value)}</a></span>`;
        }
        return `<div class="bc-field"><span class="bc-field-label">${escHtml(label)}</span>${valueHtml}</div>`;
    }).join("");

    // Pre-fill company name in the "new company" input
    newCompanyInput.value = ex.company_name || "";

    // Reset save state
    clientSelect.value         = "";
    saveExistingBtn.disabled   = true;
    saveError.style.display    = "none";

    // Reset to "existing" tab
    modeTabs.forEach((t) => t.classList.toggle("active", t.dataset.mode === "existing"));
    currentMode                    = "existing";
    modeExisting.style.display     = "block";
    modeNew.style.display          = "none";

    // Raw JSON
    rawPre.textContent    = JSON.stringify(ex, null, 2);
    rawPre.style.display  = "none";
    rawToggle.textContent = "Show raw extracted data";

    emptyState.style.display    = "none";
    contactResult.style.display = "block";
}

// ── Raw toggle ─────────────────────────────────────────────────────────────

rawToggle.addEventListener("click", () => {
    const visible = rawPre.style.display !== "none";
    rawPre.style.display  = visible ? "none" : "block";
    rawToggle.textContent = visible ? "Show raw extracted data" : "Hide raw extracted data";
});

// ── Helpers ────────────────────────────────────────────────────────────────

function escHtml(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function escAttr(s) {
    return String(s).replace(/"/g, "&quot;");
}
