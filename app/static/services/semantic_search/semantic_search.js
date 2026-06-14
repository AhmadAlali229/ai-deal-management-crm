const semanticSearchQuery = document.getElementById("semanticSearchQuery");
const semanticLimit = document.getElementById("semanticLimit");
const semanticSearchBtn = document.getElementById("semanticSearchBtn");
const clearSemanticSearchBtn = document.getElementById("clearSemanticSearchBtn");
const semanticError = document.getElementById("semanticError");
const semanticSuccess = document.getElementById("semanticSuccess");
const semanticResults = document.getElementById("semanticResults");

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
    semanticError.style.display = "none";
    semanticSuccess.style.display = "none";
}

function showError(message) {
    semanticError.textContent = message;
    semanticError.style.display = "block";
    semanticSuccess.style.display = "none";
}

function showSuccess(message) {
    semanticSuccess.textContent = message;
    semanticSuccess.style.display = "block";
    semanticError.style.display = "none";
}

function getSelectedSourceTypes() {
    return Array.from(document.querySelectorAll('input[name="sourceType"]:checked'))
        .map((input) => input.value);
}

function formatSourceType(sourceType) {
    return sourceType
        .replace("_", " ")
        .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function renderResults(results, warning) {
    if (warning && !results.length) {
        semanticResults.innerHTML = `
            <div class="empty-search">
                <h3>No indexed results</h3>
                <p>${escapeHtml(warning)}</p>
            </div>
        `;
        return;
    }

    if (!results.length) {
        semanticResults.innerHTML = `
            <div class="empty-search">
                <h3>No matches found</h3>
                <p>Try a broader query or include more source types.</p>
            </div>
        `;
        return;
    }

    semanticResults.innerHTML = results
        .map((result) => {
            const score = Math.round(Number(result.similarity || 0) * 100);
            const openLink = result.url
                ? `<a class="btn secondary" href="${escapeHtml(result.url)}" target="_blank" rel="noopener noreferrer">Open</a>`
                : "";

            return `
                <article class="semantic-result-card">
                    <div class="semantic-result-header">
                        <div>
                            <h3>${escapeHtml(result.title)}</h3>
                            <span class="pill blue">${escapeHtml(formatSourceType(result.source_type))}</span>
                        </div>
                        <strong>${score}%</strong>
                    </div>
                    <p>${escapeHtml(result.preview)}</p>
                    <div class="semantic-result-actions">
                        ${openLink}
                    </div>
                </article>
            `;
        })
        .join("");
}

async function runSemanticSearch() {
    clearMessages();

    const query = semanticSearchQuery.value.trim();
    if (!query) {
        showError("Please enter a search query.");
        return;
    }

    semanticSearchBtn.disabled = true;
    semanticSearchBtn.textContent = "Searching...";

    try {
        const response = await fetch("/api/v1/semantic-search/", {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCsrfToken()
            },
            body: JSON.stringify({
                query,
                source_types: getSelectedSourceTypes(),
                limit: Number(semanticLimit.value)
            })
        });

        if (response.status === 403 || response.status === 401) {
            window.location.href = `/login/?next=${encodeURIComponent(window.location.pathname + window.location.search)}`;
            return;
        }

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.warning || data.detail || "Semantic search failed.");
        }

        renderResults(data.results || [], data.warning);
        showSuccess(`Found ${(data.results || []).length} result(s).`);
    } catch (error) {
        showError(error.message || "Semantic search failed.");
    } finally {
        semanticSearchBtn.disabled = false;
        semanticSearchBtn.textContent = "Search";
    }
}

function clearSemanticSearch() {
    semanticSearchQuery.value = "";
    clearMessages();
    semanticResults.innerHTML = `
        <div class="empty-search">
            <h3>No search run</h3>
            <p>Enter a query and search indexed CRM data.</p>
        </div>
    `;
}

semanticSearchBtn.addEventListener("click", runSemanticSearch);
clearSemanticSearchBtn.addEventListener("click", clearSemanticSearch);
