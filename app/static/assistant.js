const button = document.querySelector("#assistant-submit");
const questionInput = document.querySelector("#assistant-question");
const statusText = document.querySelector("#assistant-status");
const answerPanel = document.querySelector("#assistant-answer");

button?.addEventListener("click", async () => {
  const question = questionInput.value.trim();
  if (!question) {
    statusText.textContent = "Add a question first.";
    return;
  }
  button.disabled = true;
  statusText.textContent = "Thinking…";
  answerPanel.textContent = "";
  try {
    const response = await fetch("/api/assistant", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": document.querySelector('meta[name="csrf-token"]').content,
      },
      body: JSON.stringify({ question }),
    });
    const result = await response.json();
    statusText.textContent = response.ok ? "Ready" : "Could not get an answer";
    answerPanel.textContent = result.message;
  } catch {
    statusText.textContent = "Connection problem";
    answerPanel.textContent = "The assistant could not be reached. Please try again.";
  } finally {
    button.disabled = false;
  }
});