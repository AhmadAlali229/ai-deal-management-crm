const SCAN_URL = "/api/v1/business-card/scan/";

const form       = document.getElementById("bcForm");
const dropZone   = document.getElementById("bcDropZone");
const browseLink = document.getElementById("bcBrowseLink");
const fileInput  = document.getElementById("bcFile");
const previewWrap= document.getElementById("bcPreviewWrap");
const previewImg = document.getElementById("bcPreviewImg");
const fileName   = document.getElementById("bcFileName");
const clearBtn   = document.getElementById("bcClearFile");
const scanBtn    = document.getElementById("bcScanBtn");
const btnLabel   = document.getElementById("bcBtnLabel");
const resetBtn   = document.getElementById("bcResetBtn");
const errorBox   = document.getElementById("bcError");
const successBox = document.getElementById("bcSuccess");

const emptyState    = document.getElementById("bcEmptyState");
const contactResult = document.getElementById("bcContactResult");
const avatarEl      = document.getElementById("bcAvatarEl");
const contactName   = document.getElementById("bcContactName");
const contactTitle  = document.getElementById("bcContactTitle");
const fieldsEl      = document.getElementById("bcFields");
const rawToggle     = document.getElementById("bcRawToggle");
const rawPre        = document.getElementById("bcRawPre");

// ── File handling ──────────────────────────────────────────────────────────

browseLink.addEventListener("click", () => fileInput.click());
dropZone.addEventListener("click", (e) => {
    if (e.target !== browseLink) fileInput.click();
});

fileInput.addEventListener("change", () => {
    if (fileInput.files.length) showPreview(fileInput.files[0]);
});

dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
});

dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));

dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    const file = e.dataTransfer.files[0];
    if (file) {
        fileInput.files = e.dataTransfer.files;
        showPreview(file);
    }
});

function showPreview(file) {
    const reader = new FileReader();
    reader.onload = (e) => {
        previewImg.src = e.target.result;
        fileName.textContent = file.name;
        dropZone.style.display = "none";
        previewWrap.style.display = "block";
        scanBtn.disabled = false;
    };
    reader.readAsDataURL(file);
}

clearBtn.addEventListener("click", () => {
    fileInput.value = "";
    previewImg.src = "";
    previewWrap.style.display = "none";
    dropZone.style.display = "block";
    scanBtn.disabled = true;
    hideMessages();
});

// ── Reset ──────────────────────────────────────────────────────────────────

resetBtn.addEventListener("click", () => {
    form.reset();
    fileInput.value = "";
    previewImg.src = "";
    previewWrap.style.display = "none";
    dropZone.style.display = "block";
    scanBtn.disabled = true;
    hideMessages();
    showEmpty();
});

// ── Submit ─────────────────────────────────────────────────────────────────

form.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideMessages();

    const csrfToken = document.querySelector('meta[name="csrf-token"]').content;
    const formData  = new FormData(form);

    setLoading(true);

    try {
        const res  = await fetch(SCAN_URL, {
            method: "POST",
            headers: { "X-CSRFToken": csrfToken },
            body: formData,
        });
        const data = await res.json();

        if (res.ok && data.status === "success") {
            showSuccess("Contact saved successfully.");
            renderContact(data.contact, data.raw_extracted);
        } else {
            const msg = data.message || "Something went wrong. Please try again.";
            showError(msg);
            showEmpty();
        }
    } catch {
        showError("Network error — could not reach the server.");
        showEmpty();
    } finally {
        setLoading(false);
    }
});

// ── Loading state ──────────────────────────────────────────────────────────

function setLoading(on) {
    scanBtn.disabled = on;
    if (on) {
        btnLabel.innerHTML = '<span class="bc-spinner"></span>Scanning…';
    } else {
        btnLabel.textContent = "Scan Card";
    }
}

// ── Messages ───────────────────────────────────────────────────────────────

function showError(msg) {
    errorBox.textContent = msg;
    errorBox.style.display = "block";
    successBox.style.display = "none";
}

function showSuccess(msg) {
    successBox.textContent = msg;
    successBox.style.display = "block";
    errorBox.style.display = "none";
}

function hideMessages() {
    errorBox.style.display = "none";
    successBox.style.display = "none";
}

// ── Result rendering ───────────────────────────────────────────────────────

function showEmpty() {
    emptyState.style.display = "flex";
    contactResult.style.display = "none";
}

function renderContact(contact, raw) {
    // Avatar initials
    const initials = (contact.name || "?")
        .split(" ")
        .slice(0, 2)
        .map((w) => w[0])
        .join("")
        .toUpperCase();
    avatarEl.textContent = initials;

    contactName.textContent = contact.name || "—";
    contactTitle.textContent = contact.title || "";

    // Build field rows
    const fields = [
        { label: "Company",  value: contact.company || raw.company_name,  link: false },
        { label: "Email",    value: contact.email,    link: "mailto:" },
        { label: "Phone",    value: contact.phone,    link: "tel:"    },
        { label: "Website",  value: raw.website,      link: ""        },
        { label: "LinkedIn", value: raw.linkedin,     link: ""        },
        { label: "Address",  value: raw.address,      link: false     },
    ];

    fieldsEl.innerHTML = fields
        .map(({ label, value, link }) => {
            let valueHtml;
            if (!value) {
                valueHtml = `<span class="bc-field-value is-null">Not found</span>`;
            } else if (link === false) {
                valueHtml = `<span class="bc-field-value">${escHtml(value)}</span>`;
            } else if (link) {
                const href = link + value;
                valueHtml = `<span class="bc-field-value"><a href="${escAttr(href)}" target="_blank" rel="noopener">${escHtml(value)}</a></span>`;
            } else {
                // auto-linkify http links
                const href = value.startsWith("http") ? value : "https://" + value;
                valueHtml = `<span class="bc-field-value"><a href="${escAttr(href)}" target="_blank" rel="noopener">${escHtml(value)}</a></span>`;
            }
            return `<div class="bc-field">
                        <span class="bc-field-label">${escHtml(label)}</span>
                        ${valueHtml}
                    </div>`;
        })
        .join("");

    // Raw JSON
    rawPre.textContent = JSON.stringify(raw, null, 2);
    rawPre.style.display = "none";
    rawToggle.textContent = "Show raw extracted data";

    emptyState.style.display = "none";
    contactResult.style.display = "block";
}

// ── Raw toggle ─────────────────────────────────────────────────────────────

rawToggle.addEventListener("click", () => {
    const visible = rawPre.style.display !== "none";
    rawPre.style.display = visible ? "none" : "block";
    rawToggle.textContent = visible ? "Show raw extracted data" : "Hide raw extracted data";
});

// ── Helpers ────────────────────────────────────────────────────────────────

function escHtml(str) {
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

function escAttr(str) {
    return String(str).replace(/"/g, "&quot;");
}
