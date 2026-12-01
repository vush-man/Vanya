import { publish, subscribe } from "../../core/bus.js";
import { createChat } from "../chat-ui/bubbles.js";
const el = id => document.getElementById(id);
const chat = createChat(el("messages"));
const state = { connection: "connecting", activity: "idle", emotion: "neutral", events: 0, avatar: "loading" };
let metrics = { session_cost: 0, daily_cost: 0, daily_cap: null, latency_ms: null };
let recipes = {};
let decay;
const money = value => "$" + value.toFixed(6);
function render() {
  el("activity").textContent = state.activity;
  el("emotion").textContent = state.emotion;
  el("connection").textContent = state.connection;
  el("composer").querySelector("button").disabled = state.connection !== "connected" || state.activity !== "idle";
}
async function loadAvatar() {
  recipes = await (await fetch("/emotion-recipes")).json();
  if (!(await fetch("/avatar.vrm", { method: "HEAD" })).ok)
    throw Error("Avatar missing. Set VANYA_AVATAR_PATH to your local VRM file.");
  const { mountAvatar } = await import("../renderer/avatar.js");
  await mountAvatar(el("avatar"));
  state.avatar = "ready";
  el("avatar-status").hidden = true;
}
loadAvatar().catch(error => {
  state.avatar = "unavailable";
  el("avatar-status").textContent = error.message.startsWith("Avatar missing") ? error.message :
    "Avatar unavailable. Check the renderer dependencies and WebGL support.";
  console.error(error);
});
const socket = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/v1`);
function sendText(text) {
  if (state.connection !== "connected" || state.activity !== "idle") throw Error("Wait for the current turn.");
  if (typeof text !== "string" || !text.trim() || text.trim().length > 8192) throw Error("Enter 1–8192 characters.");
  socket.send(JSON.stringify({ text }));
  chat.sent(text.trim());
  state.activity = "thinking";
  el("typing").hidden = false;
  render();
}
function setEmotion(tag) {
  if (!Object.hasOwn(recipes, tag)) return false;
  publish({ version: 1, turn_id: "preview", type: "emotion", tag, intensity: 1, sentence_index: 0 });
  return true;
}
window.__vanya = { sendText, setEmotion, speak: () => false,
  getState: () => ({ ...state }), getMetrics: () => ({ ...metrics }) };
socket.onopen = () => { state.connection = "connected"; render(); };
socket.onclose = () => { state.connection = "disconnected"; state.activity = "idle"; el("typing").hidden = true; render(); };
let pending = Promise.resolve();
socket.onmessage = e => {
  const event = JSON.parse(e.data);
  pending = pending.then(async () => {
    publish(event);
    if (event.type === "message_break") await new Promise(resolve => setTimeout(resolve, 320));
  });
};
subscribe(event => {
  const row = document.createElement("li");
  row.dataset.event = event.type;
  row.dataset.testid = "event";
  row.textContent = event.type + (event.type === "text_delta" ? " · " + event.text : "");
  el("events").append(row);
  state.events++;
  if (event.type === "emotion") {
    state.emotion = event.tag;
    clearTimeout(decay);
    decay = setTimeout(() => { state.emotion = "neutral"; render(); }, 5000);
  }
  if (event.type === "message_break") { chat.split(); el("typing").hidden = false; }
  if (event.type === "text_delta") { chat.text(event.text); state.activity = "replying"; el("typing").hidden = true; }
  if (event.type === "error") {
    chat.error(event.message);
    if (event.code === "invalid_input") { state.activity = "idle"; el("typing").hidden = true; }
  }
  if (event.type === "turn_end") {
    el("typing").hidden = true;
    state.activity = "idle";
    metrics = { ...event.metrics, latency_ms: event.elapsed_ms };
    el("session").textContent = money(metrics.session_cost);
    el("daily").textContent = money(metrics.daily_cost);
    el("cap").textContent = money(metrics.daily_cap);
    el("latency").textContent = Math.round(event.elapsed_ms) + " ms";
  }
  render();
});
el("toggle").onclick = () => {
  el("debug").hidden = !el("debug").hidden;
  el("toggle").setAttribute("aria-expanded", String(!el("debug").hidden));
};
el("composer").onsubmit = e => {
  e.preventDefault();
  if (!el("message").value.trim() || state.activity !== "idle") return;
  sendText(el("message").value);
  el("message").value = "";
};
