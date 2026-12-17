const form = document.querySelector("#chat-form");
const input = document.querySelector("#question");
const messages = document.querySelector("#messages");
const sendButton = document.querySelector("#send-button");
const suggestions = document.querySelector("#suggestions");

function addMessage(text, sender) {
  const row = document.createElement("div");
  row.className = `message-row ${sender}`;

  if (sender === "assistant") {
    const avatar = document.createElement("div");
    avatar.className = "assistant-avatar small";
    avatar.setAttribute("aria-hidden", "true");
    avatar.textContent = "C";
    row.append(avatar);
  }

  const content = document.createElement("div");
  content.className = "message-content";

  const bubble = document.createElement("div");
  bubble.className = `bubble ${sender === "user" ? "user-bubble" : "assistant-bubble"}`;
  bubble.textContent = text;

  const time = document.createElement("span");
  time.className = "message-time";
  time.textContent = new Intl.DateTimeFormat([], { hour: "numeric", minute: "2-digit" }).format(new Date());
  content.append(bubble, time);
  row.append(content);
  messages.append(row);
  messages.scrollTop = messages.scrollHeight;
}

async function askQuestion(question) {
  addMessage(question, "user");
  input.value = "";
  sendButton.disabled = true;
  input.disabled = true;

  const typing = document.createElement("div");
  typing.className = "typing";
  typing.textContent = "Campus Assistant is thinking…";
  typing.setAttribute("role", "status");
  messages.append(typing);
  messages.scrollTop = messages.scrollHeight;

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "The enquiry could not be sent. Please try again.");
    }
    addMessage(data.answer, "assistant");
  } catch (error) {
    addMessage(error.message || "Unable to connect right now. Please try again.", "assistant");
  } finally {
    typing.remove();
    sendButton.disabled = false;
    input.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = input.value.trim();
  if (question.length >= 2) {
    askQuestion(question);
  }
});

suggestions.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (button && !sendButton.disabled) {
    askQuestion(button.textContent);
  }
});
