toastr.options = {
  closeButton: true,
  timeOut: 0,
  extendedTimeOut: 0,
  preventDuplicates: true,
  escapeHtml: true,
};
window.onerror = (message) => toastr.error(message, "Page error");
window.onunhandledrejection = (event) =>
  toastr.error(String(event.reason), "Page error");

const $ = (id) => document.getElementById(id);
let room = null;
const lines = {};

function createMessage(id, who) {
  if (!lines[id]) {
    const message = $("log").appendChild(document.createElement("article"));
    message.className = `message ${who}`;
    message.innerHTML =
      '<span class="avatar"></span><div class="bubble"><span class="label"></span><span class="content"></span></div>';
    lines[id] = message;
  }
  return lines[id];
}

function showSkeleton(id, who) {
  const message = createMessage(id, who);
  const content = message.querySelector(".content");
  message.querySelector(".avatar").textContent = who === "you" ? "YOU" : "AI";
  message.querySelector(".label").textContent =
    who === "you" ? "You" : "Voxifiy";
  content.textContent = "";
  content.innerHTML =
    who === "you"
      ? '<span class="skeleton-lines" aria-label="Listening"><span class="skeleton-line"></span><span class="skeleton-line"></span><span class="skeleton-line"></span></span>'
      : '<span class="typing-dots" aria-label="Voxifiy is responding"><span></span><span></span><span></span></span>';
  scrollConversation();
}

function show(id, who, text) {
  const message = createMessage(id, who);
  message.querySelector(".avatar").textContent = who === "you" ? "YOU" : "AI";
  message.querySelector(".label").textContent =
    who === "you" ? "You" : "Voxifiy";
  message.querySelector(".content").textContent = text;
  scrollConversation();
}

function scrollConversation() {
  const conversation = $("log").parentElement;
  conversation.scrollTo({
    top: conversation.scrollHeight,
    behavior: "smooth",
  });
}

function setStatus(text, state = "") {
  $("status").textContent = text;
  $("status-wrap").className = `status ${state}`;
}

function setButton(active) {
  const label = $("btn").querySelector("span");
  label.textContent = active ? "Stop talking" : "Start talking";
  $("btn").classList.toggle("stop", active);
}

async function start() {
  const r = new LivekitClient.Room();
  r.on("trackSubscribed", (track) => {
    if (track.kind === "audio") document.body.appendChild(track.attach());
  });
  r.on("participantConnected", () =>
    setStatus("Listening — speak now", "listening")
  );
  r.on("dataReceived", (data, _participant, _kind, topic) => {
    if (topic === "error") {
      toastr.error(
        JSON.parse(new TextDecoder().decode(data)).message,
        "Agent error"
      );
    }
    if (topic === "latency") {
      $("delay").textContent =
        JSON.parse(new TextDecoder().decode(data)).seconds.toFixed(2) + " s";
    }
  });
  r.on("disconnected", () => {
    room = null;
    setButton(false);
    setStatus("Ready to connect");
  });
  r.registerTextStreamHandler("lk.transcription", async (reader, from) => {
    const who = from.identity === "you" ? "you" : "agent";
    const id = reader.info.attributes["lk.segment_id"] || reader.info.id;
    let text = "";
    showSkeleton(id, who);
    for await (const chunk of reader) show(id, who, (text += chunk));
  });

  const { token, url } = await (await fetch("/token")).json();
  await r.connect(url, token);
  await r.localParticipant.setMicrophoneEnabled(true);
  await r.startAudio();
  room = r;
  setButton(true);
  setStatus("Listening — speak now", "listening");
}

$("btn").onclick = async () => {
  if (room) return room.disconnect();
  $("btn").disabled = true;
  try {
    await start();
  } catch (error) {
    toastr.error(error.message, "Connection error");
  }
  $("btn").disabled = false;
};
