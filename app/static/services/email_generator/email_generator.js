const emailLoginBtn = document.getElementById("emailLoginBtn");
const emailLogoutBtn = document.getElementById("emailLogoutBtn");
const emailUsernameInput = document.getElementById("emailUsername");
const emailPasswordInput = document.getElementById("emailPassword");
const emailAuthStatus = document.getElementById("emailAuthStatus");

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

function getAccessToken() {
    return localStorage.getItem("access_token");
}

function getRefreshToken() {
    return localStorage.getItem("refresh_token");
}

function setTokens(access, refresh) {
    localStorage.setItem("access_token", access);
    localStorage.setItem("refresh_token", refresh);
    updateEmailAuthStatus();
}

function clearTokens() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    updateEmailAuthStatus();
}

function updateEmailAuthStatus() {
    if (getAccessToken()) {
        emailAuthStatus.textContent = "Logged in. Token is saved in this browser.";
    } else {
        emailAuthStatus.textContent = "Not logged in.";
    }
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

async function loginEmailPage() {
    const username = emailUsernameInput.value.trim();
    const password = emailPasswordInput.value.trim();

    if (!username || !password) {
        showEmailError("Please enter username and password.");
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
        showEmailSuccess("Logged in successfully.");

        emailPasswordInput.value = "";
    } catch (error) {
        showEmailError("Login failed. Check username/password.");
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
        updateEmailAuthStatus();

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

async function generateEmail() {
    clearEmailMessages();

    const userRequest = emailUserRequestInput.value.trim();

    if (!userRequest) {
        showEmailError("Please write a user request first.");
        return;
    }

    if (!getAccessToken()) {
        showEmailError("Please login first.");
        return;
    }

    generateEmailBtn.disabled = true;
    generateEmailBtn.textContent = "Generating...";

    try {
        const response = await apiFetchWithAuth("/api/v1/email-generator/", {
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

emailLoginBtn.addEventListener("click", loginEmailPage);
emailLogoutBtn.addEventListener("click", clearTokens);
generateEmailBtn.addEventListener("click", generateEmail);
clearEmailBtn.addEventListener("click", clearEmailPage);
copyEmailBtn.addEventListener("click", copyEmailContent);

updateEmailAuthStatus();