const discoverTab = document.getElementById("discoverTab");
const previousTab = document.getElementById("previousTab");
const discoverPanel = document.getElementById("discoverPanel");
const previousPanel = document.getElementById("previousPanel");
const productKeyInput = document.getElementById("productKey");
const targetMarketInput = document.getElementById("targetMarket");
const cityInput = document.getElementById("city");
const leadLimitInput = document.getElementById("leadLimit");
const findLeadsBtn = document.getElementById("findLeadsBtn");
const leadError = document.getElementById("leadError");
const leadResults = document.getElementById("leadResults");
const companyCount = document.getElementById("companyCount");
const averageFit = document.getElementById("averageFit");
const contactedCount = document.getElementById("contactedCount");
const previousProduct = document.getElementById("previousProduct");
const previousContacted = document.getElementById("previousContacted");
const dateFrom = document.getElementById("dateFrom");
const dateTo = document.getElementById("dateTo");
const loadPreviousBtn = document.getElementById("loadPreviousBtn");
const previousLeadRows = document.getElementById("previousLeadRows");
const dealSuggestionModal = document.getElementById("dealSuggestionModal");
const closeSuggestionBtn = document.getElementById("closeSuggestionBtn");
const suggestionContent = document.getElementById("suggestionContent");

let discoveredCompanies = [];
let previousCompanies = [];
const suggestionCache = new Map();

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
    leadError.textContent = message;
    leadError.style.display = "block";
}

function clearError() {
    leadError.style.display = "none";
}

function domainFromUrl(url) {
    if (!url) {
        return "Website not verified";
    }

    try {
        return new URL(url).hostname.replace(/^www\./, "");
    } catch (error) {
        return url;
    }
}

function formatDate(value) {
    if (!value) {
        return "Not available";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "Not available";
    }

    const day = String(date.getDate()).padStart(2, "0");
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const year = String(date.getFullYear());

    return `${day}/${month}/${year}`;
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
        throw new Error(data.warnings ? data.warnings.join(" ") : `Request failed with status ${response.status}`);
    }

    return data;
}

function getDiscoverFilters() {
    return {
        product_key: productKeyInput.value,
        target_market: targetMarketInput.value.trim() || "Saudi Arabia",
        city: cityInput.value.trim() || null,
        max_results: Number(leadLimitInput.value)
    };
}

function updateSummary(companies) {
    const totalCompanies = companies.length;
    const totalFit = companies.reduce((sum, company) => sum + Number(company.fit_score || 0), 0);
    const totalContacted = companies.filter((company) => company.is_contacted).length;

    companyCount.textContent = totalCompanies;
    averageFit.textContent = totalCompanies ? `${Math.round(totalFit / totalCompanies)}%` : "0%";
    contactedCount.textContent = totalContacted;
}

function renderWebsite(company) {
    if (!company.website) {
        return `<span class="website-link"><span class="website-icon">www</span>Website not verified</span>`;
    }

    return `
        <a class="website-link" href="${escapeHtml(company.website)}" target="_blank" rel="noopener noreferrer">
            <span class="website-icon">www</span>
            ${escapeHtml(domainFromUrl(company.website))}
        </a>
    `;
}

function renderPeople(company) {
    const people = company.people || [];

    if (!people.length) {
        return `
            <div class="people-grid">
                <div class="person-card">
                    <strong>Decision maker not found</strong>
                    <span>Review sources manually.</span>
                </div>
            </div>
        `;
    }

    return `
        <div class="people-grid">
            ${people.map((person) => {
                const phone = person.phone
                    ? `<a href="tel:${escapeHtml(person.phone)}">☎ ${escapeHtml(person.phone)}</a>`
                    : "";
                const email = person.email
                    ? `<a href="mailto:${escapeHtml(person.email)}">✉ ${escapeHtml(person.email)}</a>`
                    : "";
                const linkedin = person.linkedin_url
                    ? `<a href="${escapeHtml(person.linkedin_url)}" target="_blank" rel="noopener noreferrer"><span class="linkedin-icon">in</span>LinkedIn</a>`
                    : "";

                return `
                    <div class="person-card">
                        <strong>${escapeHtml(person.name || "Name not verified")}</strong>
                        <span>${escapeHtml(person.title || "Title not verified")}</span>
                        <div class="person-contact-list">
                            ${phone}
                            ${email}
                            ${linkedin}
                        </div>
                    </div>
                `;
            }).join("")}
        </div>
    `;
}

function renderContactedButton(company) {
    const activeClass = company.is_contacted ? " is-contacted" : "";
    const label = company.is_contacted ? "✓ Contacted" : "Mark as Contacted";

    return `
        <button class="btn contacted-toggle${activeClass}" type="button" data-company-id="${company.id}">
            ${label}
        </button>
    `;
}

function renderDealSuggestionButton(company) {
    return `
        <button class="btn secondary deal-suggestion-btn" type="button" data-suggestion-id="${company.id}">
            💡 Deal Suggestion
        </button>
    `;
}

function renderCompanyDetails(company, detailClass = "lead-card-body") {
    return `
        <div class="${detailClass}">
            <div>
                <h4>Why it fits</h4>
                <p>${escapeHtml(company.why_it_fits || "No fit summary saved.")}</p>
            </div>
            <div>
                ${renderWebsite(company)}
                ${renderPeople(company)}
                ${renderDealSuggestionButton(company)}
                ${renderContactedButton(company)}
            </div>
        </div>
    `;
}

function renderFitBlock(company) {
    const score = Number(company.fit_score || 0);

    return `
        <div class="fit-block">
            <div class="fit-label">
                <span>Fit Score</span>
                <span>${score}%</span>
            </div>
            <div class="fit-track">
                <div class="fit-fill" style="width: ${Math.max(0, Math.min(score, 100))}%;"></div>
            </div>
        </div>
    `;
}

function renderCompanyCards(companies) {
    updateSummary(companies);

    if (!companies.length) {
        leadResults.innerHTML = `
            <div class="empty-leads">
                <h3>No leads found</h3>
                <p>Try a different product, market, city, or result count.</p>
            </div>
        `;
        return;
    }

    leadResults.innerHTML = companies
        .map((company) => {
            const highConfidence = company.confidence === "high"
                ? `<span class="confidence-tag">High Confidence</span>`
                : "";

            return `
                <article class="lead-company">
                    <div class="lead-company-header">
                        <div>
                            <h3>${escapeHtml(company.company_name)}</h3>
                            <div class="lead-tags">
                                <span class="industry-tag">${escapeHtml(company.industry || "Industry not verified")}</span>
                                ${highConfidence}
                            </div>
                        </div>
                        ${renderFitBlock(company)}
                    </div>
                    ${renderCompanyDetails(company)}
                </article>
            `;
        })
        .join("");
}

async function pollLeadDiscoveryTask(taskId, { intervalMs = 2000, timeoutMs = 180000 } = {}) {
    const startedAt = Date.now();

    while (Date.now() - startedAt < timeoutMs) {
        const data = await requestJson(`/api/v1/lead-discovery/tasks/${taskId}/`);

        if (!data) {
            return { status: "error", warnings: ["Your session expired. Please log in again."] };
        }

        if (data.state === "SUCCESS") {
            return data.result;
        }

        await new Promise((resolve) => setTimeout(resolve, intervalMs));
    }

    return {
        status: "error",
        warnings: ["Lead discovery is taking longer than expected. Please check back later."]
    };
}

async function findLeads() {
    clearError();
    findLeadsBtn.disabled = true;
    findLeadsBtn.textContent = "Finding...";

    try {
        const data = await requestJson("/api/v1/lead-discovery/find/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCsrfToken()
            },
            body: JSON.stringify(getDiscoverFilters())
        });

        if (!data) {
            return;
        }

        if (data.source === "database") {
            discoveredCompanies = data.companies || [];
            renderCompanyCards(discoveredCompanies);
            return;
        }

        findLeadsBtn.textContent = "Searching the web... this can take a minute";
        const result = await pollLeadDiscoveryTask(data.task_id);

        if (result.status === "error") {
            showError((result.warnings || []).join(" ") || "Could not find leads.");
            return;
        }

        discoveredCompanies = result.companies || [];
        renderCompanyCards(discoveredCompanies);
    } catch (error) {
        showError(error.message || "Could not find leads.");
    } finally {
        findLeadsBtn.disabled = false;
        findLeadsBtn.textContent = "Find Leads";
    }
}

function previousQueryString() {
    const params = new URLSearchParams();

    if (previousProduct.value) {
        params.set("product_key", previousProduct.value);
    }

    params.set("contacted", previousContacted.value);

    if (dateFrom.value) {
        params.set("date_from", dateFrom.value);
    }

    if (dateTo.value) {
        params.set("date_to", dateTo.value);
    }

    return params.toString();
}

function renderPreviousDetail(company) {
    const highConfidence = company.confidence === "high"
        ? `<span class="confidence-tag">High Confidence</span>`
        : "";

    return `
        <tr class="previous-detail-row" data-detail-for="${company.id}" style="display: none;">
            <td colspan="6">
                <div class="previous-detail">
                    <div class="lead-tags" style="margin-bottom: 14px;">
                        <span class="industry-tag">${escapeHtml(company.industry || "Industry not verified")}</span>
                        ${highConfidence}
                        <span class="industry-tag">Discovered ${escapeHtml(formatDate(company.last_discovered_at))}</span>
                    </div>
                    ${renderFitBlock(company)}
                    ${renderCompanyDetails(company, "previous-detail-grid")}
                </div>
            </td>
        </tr>
    `;
}

function renderPreviousLeads(companies) {
    if (!companies.length) {
        previousLeadRows.innerHTML = `
            <tr>
                <td colspan="6">No previous leads match these filters.</td>
            </tr>
        `;
        return;
    }

    previousLeadRows.innerHTML = companies
        .map((company) => `
            <tr class="previous-main-row" data-expand-company-id="${company.id}">
                <td>
                    <strong>${escapeHtml(company.company_name)}</strong><br>
                    <small>${escapeHtml(company.industry || "Industry not verified")}</small>
                </td>
                <td>${escapeHtml(company.product_key)}</td>
                <td>${escapeHtml(company.fit_score || 0)}%</td>
                <td>${company.is_contacted ? "Yes" : "No"}</td>
                <td>${escapeHtml(formatDate(company.last_discovered_at))}</td>
                <td>›</td>
            </tr>
            ${renderPreviousDetail(company)}
        `)
        .join("");
}

async function loadPreviousLeads() {
    loadPreviousBtn.disabled = true;
    loadPreviousBtn.textContent = "Loading...";

    try {
        const data = await requestJson(`/api/v1/lead-discovery/previous/?${previousQueryString()}`);
        if (!data) {
            return;
        }

        previousCompanies = data.companies || [];
        renderPreviousLeads(previousCompanies);
    } catch (error) {
        previousLeadRows.innerHTML = `
            <tr>
                <td colspan="6">${escapeHtml(error.message || "Could not load previous leads.")}</td>
            </tr>
        `;
    } finally {
        loadPreviousBtn.disabled = false;
        loadPreviousBtn.textContent = "Apply Filters";
    }
}

function updateCompanyInLists(updatedCompany) {
    discoveredCompanies = discoveredCompanies.map((company) => (
        company.id === updatedCompany.id ? updatedCompany : company
    ));
    previousCompanies = previousCompanies.map((company) => (
        company.id === updatedCompany.id ? updatedCompany : company
    ));

    if (previousContacted.value === "yes") {
        previousCompanies = previousCompanies.filter((company) => company.is_contacted);
    }

    if (previousContacted.value === "no") {
        previousCompanies = previousCompanies.filter((company) => !company.is_contacted);
    }

    renderCompanyCards(discoveredCompanies);
    renderPreviousLeads(previousCompanies);
}

async function toggleContacted(companyId) {
    const allCompanies = [...discoveredCompanies, ...previousCompanies];
    const company = allCompanies.find((item) => String(item.id) === String(companyId));

    if (!company) {
        return;
    }

    try {
        const data = await requestJson(`/api/v1/lead-discovery/${companyId}/contacted/`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCsrfToken()
            },
            body: JSON.stringify({
                is_contacted: !company.is_contacted
            })
        });

        if (data && data.company) {
            updateCompanyInLists(data.company);
        }
    } catch (error) {
        showError(error.message || "Could not update contacted status.");
    }
}

function renderSuggestion(suggestion) {
    return `
        <div class="suggestion-item">
            <strong>Recommended angle</strong>
            <span>${escapeHtml(suggestion.recommended_angle || "No recommendation generated.")}</span>
        </div>
        <div class="suggestion-item">
            <strong>Suggested product</strong>
            <span>${escapeHtml(suggestion.suggested_product || "No product suggestion generated.")}</span>
        </div>
        <div class="suggestion-item">
            <strong>Tone</strong>
            <span>${escapeHtml(suggestion.tone || "No tone generated.")}</span>
        </div>
        <div class="suggestion-item">
            <strong>Opening line</strong>
            <span>${escapeHtml(suggestion.opening_line || "No opening line generated.")}</span>
        </div>
    `;
}

async function openSuggestion(companyId) {
    dealSuggestionModal.style.display = "grid";
    suggestionContent.textContent = "Loading...";

    if (suggestionCache.has(companyId)) {
        suggestionContent.innerHTML = renderSuggestion(suggestionCache.get(companyId));
        return;
    }

    try {
        const suggestion = await requestJson(`/api/v1/lead-discovery/${companyId}/deal-suggestion/`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCsrfToken()
            },
            body: JSON.stringify({})
        });

        if (!suggestion) {
            return;
        }

        suggestionCache.set(companyId, suggestion);
        suggestionContent.innerHTML = renderSuggestion(suggestion);
    } catch (error) {
        suggestionContent.textContent = error.message || "Could not generate suggestion.";
    }
}

function closeSuggestion() {
    dealSuggestionModal.style.display = "none";
}

function togglePreviousDetail(companyId) {
    const row = previousLeadRows.querySelector(`[data-detail-for="${companyId}"]`);

    if (!row) {
        return;
    }

    row.style.display = row.style.display === "none" ? "table-row" : "none";
}

function showTab(tabName) {
    const isPrevious = tabName === "previous";
    discoverTab.classList.toggle("active", !isPrevious);
    previousTab.classList.toggle("active", isPrevious);
    discoverPanel.style.display = isPrevious ? "none" : "block";
    previousPanel.style.display = isPrevious ? "block" : "none";

    if (isPrevious && !previousCompanies.length) {
        loadPreviousLeads();
    }
}

findLeadsBtn.addEventListener("click", findLeads);
loadPreviousBtn.addEventListener("click", loadPreviousLeads);
discoverTab.addEventListener("click", () => showTab("discover"));
previousTab.addEventListener("click", () => showTab("previous"));
closeSuggestionBtn.addEventListener("click", closeSuggestion);
dealSuggestionModal.addEventListener("click", (event) => {
    if (event.target === dealSuggestionModal) {
        closeSuggestion();
    }
});

document.addEventListener("click", (event) => {
    const contactedButton = event.target.closest(".contacted-toggle");
    const suggestionButton = event.target.closest("[data-suggestion-id]");
    const previousRow = event.target.closest(".previous-main-row");

    if (contactedButton) {
        toggleContacted(contactedButton.dataset.companyId);
        return;
    }

    if (suggestionButton) {
        openSuggestion(suggestionButton.dataset.suggestionId);
        return;
    }

    if (previousRow) {
        togglePreviousDetail(previousRow.dataset.expandCompanyId);
    }
});
