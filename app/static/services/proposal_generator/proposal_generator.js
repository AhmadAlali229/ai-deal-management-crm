const generateProposalBtn = document.getElementById("generateProposalBtn");
const clearProposalBtn = document.getElementById("clearProposalBtn");
const copyProposalBtn = document.getElementById("copyProposalBtn");
const proposalGenerator = document.getElementById("proposalGenerator");
const proposalUserRequestInput = document.getElementById("proposalUserRequest");
const proposalError = document.getElementById("proposalError");
const proposalSuccess = document.getElementById("proposalSuccess");
const proposalResultArea = document.getElementById("proposalResultArea");
const proposalTitle = document.getElementById("proposalTitle");
const clientSummaryGenerated = document.getElementById("clientSummaryGenerated");
const problemStatement = document.getElementById("problemStatement");
const proposedSolution = document.getElementById("proposedSolution");
const expectedValue = document.getElementById("expectedValue");
const nextStep = document.getElementById("nextStep");
const proposalDate = document.getElementById("proposalDate");
const proposalPdf = document.getElementById("proposalPdf");
const downloadProposalBtn = document.getElementById("downloadProposalBtn");
const printProposalBtn = document.getElementById("printProposalBtn");
const savedProposalLink = document.getElementById("savedProposalLink");

let latestProposalData = null;
const selectedClientId = proposalGenerator ? proposalGenerator.dataset.clientId : "";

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

function formatWesternDate(value) {
    const date = value instanceof Date ? value : new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "";
    }

    const day = String(date.getDate()).padStart(2, "0");
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const year = String(date.getFullYear());

    return `${day}/${month}/${year}`;
}

async function generateProposal() {
    clearProposalMessages();

    const userRequest = proposalUserRequestInput.value.trim();
    if (!userRequest) {
        showProposalError("Please write a user request first.");
        return;
    }

    generateProposalBtn.disabled = true;
    generateProposalBtn.textContent = "Generating...";

    try {
        const response = await fetch("/api/v1/proposal-generator/", {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCsrfToken()
            },
            body: JSON.stringify({
                user_request: userRequest,
                client_id: selectedClientId || null
            })
        });

        if (response.status === 403 || response.status === 401) {
            window.location.href = `/login/?next=${encodeURIComponent(window.location.pathname + window.location.search)}`;
            return;
        }

        if (!response.ok) {
            throw new Error(`Request failed with status ${response.status}`);
        }

        const data = await response.json();
        latestProposalData = data;
        proposalResultArea.style.display = "block";
        setTextOrEmpty(proposalTitle, data.proposal_title, "Proposal");
        setTextOrEmpty(clientSummaryGenerated, data.client_summary, "No client summary generated.");
        setTextOrEmpty(problemStatement, data.problem_statement, "No problem statement generated.");
        setTextOrEmpty(proposedSolution, data.proposed_solution, "No proposed solution generated.");
        setTextOrEmpty(expectedValue, data.expected_value, "No expected value generated.");
        setTextOrEmpty(nextStep, data.next_step, "No next step generated.");
        proposalDate.textContent = formatWesternDate(new Date());

        if (data.proposal && data.proposal.pdf_url) {
            savedProposalLink.href = data.proposal.pdf_url;
            savedProposalLink.style.display = "inline-flex";
            showProposalSuccess("Proposal generated and saved.");
        } else {
            savedProposalLink.style.display = "none";
            savedProposalLink.removeAttribute("href");

            if (data.save_error) {
                showProposalError(data.save_error);
            } else {
                showProposalSuccess("Proposal generated successfully.");
            }
        }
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
    setTextOrEmpty(proposalTitle, null, "Proposal");
    setTextOrEmpty(clientSummaryGenerated, null, "No client summary generated yet.");
    setTextOrEmpty(problemStatement, null, "No problem statement generated yet.");
    setTextOrEmpty(proposedSolution, null, "No proposed solution generated yet.");
    setTextOrEmpty(expectedValue, null, "No expected value generated yet.");
    setTextOrEmpty(nextStep, null, "No next step generated yet.");
    proposalDate.textContent = "";
    savedProposalLink.style.display = "none";
    savedProposalLink.removeAttribute("href");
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

function openProposalPrintWindow() {
    if (!latestProposalData) {
        showProposalError("Generate a proposal first.");
        return;
    }

    const printWindow = window.open("", "_blank");
    if (!printWindow) {
        showProposalError("Popup blocked. Allow popups to download or print the proposal.");
        return;
    }

    printWindow.document.write(`
<!doctype html>
<html>
<head>
    <title>${proposalTitle.textContent || "Proposal"}</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f4f7f5;
            color: #1a2e25;
            padding: 30px;
        }
        .pdf-page {
            background: #ffffff;
            margin: 0 auto;
            padding: 36px;
            width: 760px;
            min-height: 920px;
            border: 1px solid #edf3ef;
        }
        .pdf-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            border-bottom: 2px solid #e8f8f2;
            padding-bottom: 18px;
            margin-bottom: 24px;
        }
        .pdf-header img {
            max-width: 150px;
            max-height: 52px;
            object-fit: contain;
        }
        .pdf-title-block {
            text-align: right;
        }
        .pdf-title {
            font-size: 28px;
            font-weight: 800;
            color: #1a7a55;
        }
        .pdf-section {
            margin: 20px 0;
        }
        .pdf-section h3 {
            color: #1a7a55;
            margin: 0 0 10px;
            font-size: 16px;
        }
        .pdf-section p,
        .pdf-section li {
            color: #4a6355;
            line-height: 1.65;
            font-size: 14px;
        }
        @media print {
            body {
                background: #ffffff;
                padding: 0;
            }
            .pdf-page {
                border: 0;
                width: auto;
                min-height: auto;
            }
        }
    </style>
</head>
<body>${proposalPdf.outerHTML}</body>
</html>
`);
    printWindow.document.close();
    printWindow.focus();
    printWindow.print();
}

generateProposalBtn.addEventListener("click", generateProposal);
clearProposalBtn.addEventListener("click", clearProposalPage);
copyProposalBtn.addEventListener("click", copyFullProposal);
downloadProposalBtn.addEventListener("click", openProposalPrintWindow);
printProposalBtn.addEventListener("click", openProposalPrintWindow);
