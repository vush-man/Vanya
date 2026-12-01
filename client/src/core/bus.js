const bus = new EventTarget();
/** @param {import("./v1").Event} event */
export const publish = event => bus.dispatchEvent(new CustomEvent("protocol", { detail: event }));
export const subscribe = handler => bus.addEventListener("protocol", e => handler(e.detail));
