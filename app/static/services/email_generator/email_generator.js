const generateEmailBtn = document.getElementById("generateEmailBtn");
const clearEmailBtn = document.getElementById("clearEmailBtn");
const copyEmailBtn = document.getElementById("copyEmailBtn");
const emailUserRequestInput = document.getElementById("emailUserRequest");
const emailError = document.getElementById("emailError");
const emailSuccess = document.getElementById("emailSuccess");
const emailResultArea = document.getElementById("emailResultArea");
const emailSubject = document.getElementById("emailSubject");
const emailContact = document.getElementById("emailContact");
const emailContent = document.getElementById("emailContent");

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

function showEmailError(message) {
    emailError.textContent = message;
    emailError.style.display = "block";
    emailSuccess.style.display = "none";
}

function showEmailSuccess(message) {
    emailSuccess.textContent = message;
    emailSuccess.style.display = "block";
    emailError.style.display = "none";
}

function clearEmailMessages() {
    emailError.style.display = "none";
    emailSuccess.style.display = "none";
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

async function generateEmail() {
    clearEmailMessages();

    const userRequest = emailUserRequestInput.value.trim();
    if (!userRequest) {
        showEmailError("Please write a user request first.");
        return;
    }

    generateEmailBtn.disabled = true;
    generateEmailBtn.textContent = "Generating...";

    try {
        const response = await fetch("/api/v1/email-generator/", {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCsrfToken()
            },
            body: JSON.stringify({ user_request: userRequest })
        });

        if (response.status === 403 || response.status === 401) {
            window.location.href = `/login/?next=${encodeURIComponent(window.location.pathname + window.location.search)}`;
            return;
        }

        if (!response.ok) {
            throw new Error(`Request failed with status ${response.status}`);
        }

        const data = await response.json();
        emailResultArea.style.display = "block";
        setTextOrEmpty(emailSubject, data.subject, "No subject generated.");
        setTextOrEmpty(emailContact, data.contact_email, "No contact email found.");
        setTextOrEmpty(emailContent, data.email_content, "No email content generated.");
        showEmailSuccess("Email generated successfully.");
    } catch (error) {
        showEmailError(error.message || "Something went wrong while generating the email.");
        console.error(error);
    } finally {
        generateEmailBtn.disabled = false;
        generateEmailBtn.textContent = "Generate Email";
    }
}

function clearEmailPage() {
    emailUserRequestInput.value = "";
    emailResultArea.style.display = "none";
    clearEmailMessages();
    setTextOrEmpty(emailSubject, null, "No subject generated yet.");
    setTextOrEmpty(emailContact, null, "No contact email found.");
    setTextOrEmpty(emailContent, null, "No email content generated yet.");
}

async function copyEmailContent() {
    const content = emailContent.textContent.trim();
    if (!content || emailContent.classList.contains("empty-state")) {
        showEmailError("There is no email content to copy.");
        return;
    }

    await navigator.clipboard.writeText(content);
    showEmailSuccess("Email content copied.");
}

generateEmailBtn.addEventListener("click", generateEmail);
clearEmailBtn.addEventListener("click", clearEmailPage);
copyEmailBtn.addEventListener("click", copyEmailContent);
