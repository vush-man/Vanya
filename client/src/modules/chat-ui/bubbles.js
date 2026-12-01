export function createChat(list) {
  let reply = null;
  function bubble(role, text) {
    const element = document.createElement("p");
    element.dataset.testid = role + "-bubble";
    element.className = "bubble " + role;
    element.textContent = text;
    list.append(element);
    list.scrollTop = list.scrollHeight;
    return element;
  }
  return {
    sent(text) { reply = null; bubble("user", text); },
    text(text) {
      if (reply) reply.append(" " + text);
      else reply = bubble("vanya", text);
      list.scrollTop = list.scrollHeight;
    },
    split() { reply = null; },
    error(message) { bubble("notice", message); }
  };
}
