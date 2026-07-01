const form = document.getElementById("upload-form");
const fileInput = document.getElementById("file");
const dropzone = document.getElementById("dropzone");
const dropLabel = document.getElementById("dropzone-label");
const result = document.getElementById("result");
const resultUrl = document.getElementById("result-url");
const preview = document.getElementById("preview");
const errorBox = document.getElementById("error");
const submit = document.getElementById("submit");
const colorInput = document.getElementById("color");
const frameSelect = document.getElementById("frame_id");
const tvHost = document.getElementById("tv-host");
const sendTv = document.getElementById("send-tv");
const tvStatus = document.getElementById("tv-status");

const placeholder = dropLabel.textContent;

let currentToken = null;
tvHost.value = localStorage.getItem("tvHost") || "";

function selectFile(file) {
  if (!file) return;
  const transfer = new DataTransfer();
  transfer.items.add(file);
  fileInput.files = transfer.files;
  dropLabel.textContent = file.name;
}

dropzone.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropzone.classList.add("over");
});

dropzone.addEventListener("dragleave", () => dropzone.classList.remove("over"));

dropzone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropzone.classList.remove("over");
  selectFile(event.dataTransfer.files[0]);
});

fileInput.addEventListener("change", () => {
  dropLabel.textContent = fileInput.files[0]?.name || placeholder;
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorBox.hidden = true;

  if (!fileInput.files[0]) {
    showError("Choose an image first.");
    return;
  }

  const body = new FormData();
  body.append("file", fileInput.files[0]);

  const output = form.querySelector('input[name="output"]:checked').value;
  if (output === "cover") {
    body.append("fit", "cover");
  } else {
    body.append("fit", "contain");
    body.append("fill", output);
    if (output === "color") body.append("color", colorInput.value);
    if (output === "frame") body.append("frame_id", frameSelect.value);
  }

  submit.disabled = true;
  submit.textContent = "Working…";

  try {
    const response = await fetch("/api/images", { method: "POST", body });
    const payload = await response.json();
    if (!response.ok) {
      showError(payload.detail || "Upload failed.");
      return;
    }
    resultUrl.textContent = payload.url;
    resultUrl.href = payload.url;
    preview.src = payload.url;
    currentToken = payload.url.split("/").pop();
    tvStatus.hidden = true;
    result.hidden = false;
  } catch {
    showError("Network error.");
  } finally {
    submit.disabled = false;
    submit.textContent = "Create link";
  }
});

document.getElementById("copy").addEventListener("click", () => {
  navigator.clipboard.writeText(resultUrl.textContent);
});

sendTv.addEventListener("click", async () => {
  const host = tvHost.value.trim();
  if (!host) {
    setTvStatus("Enter your TV's IP address first.");
    return;
  }
  if (!currentToken) return;

  localStorage.setItem("tvHost", host);
  sendTv.disabled = true;
  setTvStatus("Sending… accept the prompt on your TV if it appears.");

  try {
    const response = await fetch("/api/frame/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        token: currentToken,
        host,
        tv_token: localStorage.getItem("tvToken"),
      }),
    });
    const payload = await response.json();
    if (!response.ok) {
      setTvStatus(payload.detail || "Could not send to the TV.");
      return;
    }
    if (payload.tv_token) localStorage.setItem("tvToken", payload.tv_token);
    setTvStatus("Sent to your Frame ✓");
  } catch {
    setTvStatus("Network error talking to the server.");
  } finally {
    sendTv.disabled = false;
  }
});

function setTvStatus(message) {
  tvStatus.textContent = message;
  tvStatus.hidden = false;
}

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = false;
}
