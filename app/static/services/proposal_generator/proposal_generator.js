const proposalLoginBtn = document.getElementById("proposalLoginBtn");
const proposalLogoutBtn = document.getElementById("proposalLogoutBtn");
const proposalUsernameInput = document.getElementById("proposalUsername");
const proposalPasswordInput = document.getElementById("proposalPassword");
const proposalAuthStatus = document.getElementById("proposalAuthStatus");

const generateProposalBtn = document.getElementById("generateProposalBtn");
const clearProposalBtn = document.getElementById("clearProposalBtn");
const copyProposalBtn = document.getElementById("copyProposalBtn");

const proposalUserRequestInput = document.getElementById("proposalUserRequest");

const proposalError = document.getElementById("proposalError");
const proposalSuccess = document.getElementById("proposalSuccess");
const proposalResultArea = document.getElementById("proposalResultArea");

const proposalTitle = document.getElementById("proposalTitle");
const clientSummary = document.getElementById("clientSummary");
const problemStatement = document.getElementById("problemStatement");
const proposedSolution = document.getElementById("proposedSolution");
const expectedValue = document.getElementById("expectedValue");
const nextStep = document.getElementById("nextStep");

let latestProposalData = null;

function getAccessToken() {
    return localStorage.getItem("access_token");
}

function getRefreshToken() {
    return localStorage.getItem("refresh_token");
}

function setTokens(access, refresh) {
    localStorage.setItem("access_token", access);
    localStorage.setItem("refresh_token", refresh);
    updateProposalAuthStatus();
}

function clearTokens() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    updateProposalAuthStatus();
}

function updateProposalAuthStatus() {
    if (getAccessToken()) {
        proposalAuthStatus.textContent = "Logged in. Token is saved in this browser.";
    } else {
        proposalAuthStatus.textContent = "Not logged in.";
    }
}

function showProposalError(message) {
    proposalError.textContent = message;
    proposalError.style.display = "block";
    proposalSuccess.style.display = "none";
}

function showProposalSuccess(message) {
    proposalSuccess.textContent = message;
    proposalSuccess.style.display = "block";
    proposalError.style.display = "none";
}

function clearProposalMessages() {
    proposalError.style.display = "none";
    proposalSuccess.style.display = "none";
}

function setTextOrEmpty(element, value, emptyMessage) {
    if (value) {
        element.textContent = value;
        element.classList.remove("empty-state");
    } else {
        element.textContent = emptyMessage;
        element.classList.add("empty-state");
    }
}

async function loginProposalPage() {
    const username = proposalUsernameInput.value.trim();
    const password = proposalPasswordInput.value.trim();

    if (!username || !password) {
        showProposalError("Please enter username and password.");
        return;
    }

    try {
        const response = await fetch("/api/auth/login/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                username: username,
                password: password
            })
        });

        if (!response.ok) {
            throw new Error(`Login failed with status ${response.status}`);
        }

        const data = await response.json();

        setTokens(data.access, data.refresh);
        showProposalSuccess("Logged in successfully.");

        proposalPasswordInput.value = "";
    } catch (error) {
        showProposalError("Login failed. Check username/password.");
        console.error(error);
    }
}

async function refreshAccessToken() {
    const refreshToken = getRefreshToken();

    if (!refreshToken) {
        return null;
    }

    try {
        const response = await fetch("/api/auth/refresh/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                refresh: refreshToken
            })
        });

        if (!response.ok) {
            clearTokens();
            return null;
        }

        const data = await response.json();

        localStorage.setItem("access_token", data.access);
        updateProposalAuthStatus();

        return data.access;
    } catch (error) {
        clearTokens();
        return null;
    }
}

async function apiFetchWithAuth(url, options) {
    let accessToken = getAccessToken();

    let response = await fetch(url, {
        ...options,
        headers: {
            ...options.headers,
            "Authorization": `Bearer ${accessToken}`
        }
    });

    if (response.status === 401) {
        accessToken = await refreshAccessToken();

        if (!accessToken) {
            throw new Error("Authentication expired. Please login again.");
        }

        response = await fetch(url, {
            ...options,
            headers: {
                ...options.headers,
                "Authorization": `Bearer ${accessToken}`
            }
        });
    }

    return response;
}

async function generateProposal() {
    clearProposalMessages();

    const userRequest = proposalUserRequestInput.value.trim();

    if (!userRequest) {
        showProposalError("Please write a user request first.");
        return;
    }

    if (!getAccessToken()) {
        showProposalError("Please login first.");
        return;
    }

    generateProposalBtn.disabled = true;
    generateProposalBtn.textContent = "Generating...";

    try {
        const response = await apiFetchWithAuth("/api/v1/proposal-generator/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                user_request: userRequest
            })
        });

        if (!response.ok) {
            throw new Error(`Request failed with status ${response.status}`);
        }

        const data = await response.json();

        latestProposalData = data;
        proposalResultArea.style.display = "block";

        setTextOrEmpty(proposalTitle, data.proposal_title, "No title generated.");
        setTextOrEmpty(clientSummary, data.client_summary, "No client summary generated.");
        setTextOrEmpty(problemStatement, data.problem_statement, "No problem statement generated.");
        setTextOrEmpty(proposedSolution, data.proposed_solution, "No proposed solution generated.");
        setTextOrEmpty(expectedValue, data.expected_value, "No expected value generated.");
        setTextOrEmpty(nextStep, data.next_step, "No next step generated.");

        showProposalSuccess("Proposal generated successfully.");
    } catch (error) {
        showProposalError(error.message || "Something went wrong while generating the proposal.");
        console.error(error);
    } finally {
        generateProposalBtn.disabled = false;
        generateProposalBtn.textContent = "Generate Proposal";
    }
}

function clearProposalPage() {
    proposalUserRequestInput.value = "";
    proposalResultArea.style.display = "none";
    latestProposalData = null;
    clearProposalMessages();

    setTextOrEmpty(proposalTitle, null, "No title generated yet.");
    setTextOrEmpty(clientSummary, null, "No client summary generated yet.");
    setTextOrEmpty(problemStatement, null, "No problem statement generated yet.");
    setTextOrEmpty(proposedSolution, null, "No proposed solution generated yet.");
    setTextOrEmpty(expectedValue, null, "No expected value generated yet.");
    setTextOrEmpty(nextStep, null, "No next step generated yet.");
}

function buildFullProposalText(data) {
    return `
Proposal Title:
${data.proposal_title || ""}

Client Summary:
${data.client_summary || ""}

Problem Statement:
${data.problem_statement || ""}

Proposed Solution:
${data.proposed_solution || ""}

Expected Value:
${data.expected_value || ""}

Next Step:
${data.next_step || ""}
`.trim();
}

async function copyFullProposal() {
    if (!latestProposalData) {
        showProposalError("There is no proposal to copy.");
        return;
    }

    const fullProposal = buildFullProposalText(latestProposalData);

    if (!fullProposal) {
        showProposalError("There is no proposal content to copy.");
        return;
    }

    await navigator.clipboard.writeText(fullProposal);
    showProposalSuccess("Full proposal copied.");
}

proposalLoginBtn.addEventListener("click", loginProposalPage);
proposalLogoutBtn.addEventListener("click", clearTokens);
generateProposalBtn.addEventListener("click", generateProposal);
clearProposalBtn.addEventListener("click", clearProposalPage);
copyProposalBtn.addEventListener("click", copyFullProposal);

updateProposalAuthStatus();