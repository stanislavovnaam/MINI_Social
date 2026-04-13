import "https://cdn.jsdelivr.net/npm/emoji-picker-element@^1/index.js";

const trigger = document.getElementById("compose-add-emoji");
const textarea = document.getElementById("compose-content");
let popover = null;

function syncTheme() {
  if (!popover) return;
  popover.classList.toggle("dark-mode", document.documentElement.classList.contains("dark-mode"));
}

function closePopover() {
  popover?.remove();
  popover = null;
  if (trigger) trigger.setAttribute("aria-expanded", "false");
}

window.closeEmojiWcPopover = closePopover;

if (trigger && textarea) {
  trigger.addEventListener("click", () => {
    if (popover) {
      closePopover();
      return;
    }
    trigger.setAttribute("aria-expanded", "true");
    popover = document.createElement("div");
    popover.style.position = "absolute";
    popover.style.zIndex = "40";
    const rect = trigger.getBoundingClientRect();
    popover.style.left = `${rect.left}px`;
    popover.style.top = `${rect.bottom + 4}px`;
    const picker = document.createElement("emoji-picker");
    picker.addEventListener("emoji-click", (event) => {
      const emoji = event.detail.unicode;
      const start = textarea.selectionStart ?? textarea.value.length;
      const end = textarea.selectionEnd ?? textarea.value.length;
      const next = textarea.value.slice(0, start) + emoji + textarea.value.slice(end);
      if (next.length > Number(textarea.maxLength || 9999)) return;
      textarea.value = next;
      const pos = start + emoji.length;
      textarea.setSelectionRange(pos, pos);
      textarea.dispatchEvent(new Event("input", { bubbles: true }));
      textarea.focus();
    });
    popover.appendChild(picker);
    document.body.appendChild(popover);
    syncTheme();
  });

  document.addEventListener("click", (event) => {
    if (!popover) return;
    if (event.target === trigger || popover.contains(event.target)) return;
    closePopover();
  });

  new MutationObserver(syncTheme).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
}
