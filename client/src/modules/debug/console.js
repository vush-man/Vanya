import { publish, subscribe } from "../../core/bus.js";
const el = id => document.getElementById(id);
const socket = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/v1`);
const state = { connection: "connecting", activity: "idle", events: 0 };
let metrics = { session_cost: 0, daily_cost: 0, daily_cap: null };
const money = value => "$" + value.toFixed(6);
function render() {
  el("connection").textContent = state.connection;
  el("activity").textContent = state.activity;
  el("composer").querySelector("button").disabled = state.connection !== "connected" || state.activity !== "idle";
}
function sendText(text) {
  if (state.connection !== "connected" || state.activity !== "idle") throw Error("Console is busy or disconnected.");
  if (typeof text !== "string" || !text.trim() || text.trim().length > 8192) throw Error("Enter 1–8192 characters.");
  socket.send(JSON.stringify({ text }));
  state.activity = "thinking";
  render();
}
window.__vanya = { sendText, getState: () => ({ ...state }), getMetrics: () => ({ ...metrics }) };
socket.onopen = () => { state.connection = "connected"; render(); };
socket.onclose = () => { state.connection = "disconnected"; state.activity = "idle"; render(); };
socket.onmessage = e => publish(JSON.parse(e.data));
subscribe(event => {
  const row = document.createElement("li");
  row.dataset.event = event.type;
  const type = document.createElement("code");
  type.textContent = event.type;
  const detail = document.createElement("span");
  const descriptions = {
    text_delta: event.text, emotion: event.tag, gesture: event.name, message_break: "Next bubble",
    audio_chunk: `Sentence ${event.sentence_index + 1} · ${event.speech_text}`,
    error: event.message, turn_end: event.final_text
  };
  detail.textContent = descriptions[event.type];
  row.append(type, detail);
  el("events").append(row);
  el("empty").hidden = true;
  state.events++;
  if (event.type === "audio_chunk") state.activity = "speaking";
  if (event.type === "error" && event.code === "invalid_input") state.activity = "idle";
  if (event.type === "turn_end") {
    state.activity = "idle";
    metrics = event.metrics;
    el("session").textContent = money(metrics.session_cost);
    el("daily").textContent = money(metrics.daily_cost);
    el("cap").textContent = money(metrics.daily_cap);
  }
  render();
});
el("composer").onsubmit = e => {
  e.preventDefault();
  if (!el("message").value.trim()) return;
  sendText(el("message").value);
  el("message").value = "";
};
