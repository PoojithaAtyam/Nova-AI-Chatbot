
const chatArea = document.getElementById("chat-area");
const welcome = document.getElementById("welcome");
const messageInput = document.getElementById("message-input");
const sendBtn = document.getElementById("send-btn");
const newChatBtn = document.getElementById("new-chat");
const conversationList = document.getElementById("conversation-list");
const uploadBtn = document.getElementById("upload-btn");
const fileInput = document.getElementById("file-input");
const fileName = document.getElementById("file-name");
const voiceBtn = document.getElementById("voice-btn");

let currentConversationId = null;
let uploadedFile = null;

function addMessage(role, content) {
    if (welcome) welcome.style.display = "none";

    const message = document.createElement("div");
    message.className = `message ${role}`;
    message.textContent = content;

    chatArea.appendChild(message);
    chatArea.scrollTop = chatArea.scrollHeight;

    return message;
}

async function loadConversations() {
    try {
        const response = await fetch("/api/conversations");
        if (!response.ok) throw new Error("Could not load conversations");

        const conversations = await response.json();
        conversationList.innerHTML = "";

        conversations.forEach(conversation => {
            const button = document.createElement("button");
            button.textContent = conversation.title || "New Chat";
            button.addEventListener("click", () => {
                openConversation(conversation.id);
            });
            conversationList.appendChild(button);
        });
    } catch (error) {
        console.error("Conversation loading error:", error);
    }
}

async function openConversation(id) {
    try {
        const response = await fetch(`/api/conversations/${id}`);
        if (!response.ok) throw new Error("Could not open conversation");

        const data = await response.json();
        currentConversationId = id;
        chatArea.innerHTML = "";

        data.messages.forEach(message => {
            addMessage(message.role, message.content);
        });
    } catch (error) {
        console.error(error);
        alert("Could not open this conversation.");
    }
}

async function sendMessage() {
    const message = messageInput.value.trim();

    if (!message && !uploadedFile) return;

    if (!currentConversationId) {
        try {
            const response = await fetch("/api/conversations", {
                method: "POST"
            });

            if (!response.ok) throw new Error("Could not create conversation");

            const data = await response.json();
            currentConversationId = data.id;
        } catch (error) {
            console.error(error);
            alert("Could not create a new chat. Check the server terminal.");
            return;
        }
    }

    if (uploadedFile) {
        try {
            const formData = new FormData();
            formData.append("file", uploadedFile);

            const uploadResponse = await fetch(
                `/api/upload/${currentConversationId}`,
                {
                    method: "POST",
                    body: formData
                }
            );

            if (!uploadResponse.ok) {
                throw new Error(await uploadResponse.text());
            }

            uploadedFile = null;
            fileInput.value = "";
            fileName.textContent = "";
        } catch (error) {
            console.error(error);
            alert("File upload failed: " + error.message);
            return;
        }
    }

    if (!message) return;

    addMessage("user", message);
    messageInput.value = "";

    const loading = addMessage("assistant", "Nova is thinking...");

    sendBtn.disabled = true;

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                conversation_id: currentConversationId,
                message: message
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Something went wrong");
        }

        loading.textContent = data.response || data.reply || "I couldn't generate a response.";

        loadConversations();
    } catch (error) {
        console.error("Chat error:", error);
        loading.textContent = "Sorry, something went wrong: " + error.message;
    } finally {
        sendBtn.disabled = false;
        messageInput.focus();
    }
}

sendBtn.addEventListener("click", sendMessage);

messageInput.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
});

newChatBtn.addEventListener("click", () => {
    currentConversationId = null;
    chatArea.innerHTML = `
        <div class="welcome" id="welcome">
            <div class="logo">✦</div>
            <h1>Hey, I'm Nova.</h1>
            <p>Your personal AI assistant. What can I help you with today?</p>
        </div>
    `;
    messageInput.value = "";
    uploadedFile = null;
    fileName.textContent = "";
});

document.querySelectorAll(".suggestion").forEach(button => {
    button.addEventListener("click", () => {
        messageInput.value = button.textContent;
        messageInput.focus();
    });
});

uploadBtn.addEventListener("click", () => fileInput.click());

fileInput.addEventListener("change", () => {
    uploadedFile = fileInput.files[0] || null;
    fileName.textContent = uploadedFile ? uploadedFile.name : "";
});

loadConversations();

// Voice input (browser support varies)
if ("webkitSpeechRecognition" in window || "SpeechRecognition" in window) {
    const SpeechRecognition =
        window.SpeechRecognition || window.webkitSpeechRecognition;

    const recognition = new SpeechRecognition();
    recognition.lang = "en-US";

    voiceBtn.addEventListener("click", () => {
        recognition.start();
    });

    recognition.onresult = event => {
        messageInput.value += event.results[0][0].transcript;
    };
} else {
    voiceBtn.addEventListener("click", () => {
        alert("Voice input is not supported by this browser.");
    });
}
