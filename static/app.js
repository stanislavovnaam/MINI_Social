const root = document.documentElement;
const themeToggle = document.getElementById("theme-toggle");
const maxImagesPerPost = 4;
const maxPostImageBytes = 300 * 1024;
const composeItems = [];
const urlPattern = /^https?:\/\/\S+$/i;

if (themeToggle) {
  const sync = () => themeToggle.setAttribute("aria-checked", root.classList.contains("dark-mode") ? "true" : "false");
  sync();
  themeToggle.addEventListener("click", () => {
    root.classList.toggle("dark-mode");
    localStorage.setItem("minisocial-theme", root.classList.contains("dark-mode") ? "dark" : "light");
    sync();
  });
}

const composeModal = document.getElementById("compose-modal");
const openComposeModal = document.getElementById("open-compose");
const closeComposeModal = document.getElementById("close-compose");
const composeForm = document.getElementById("compose-form");
const composeContent = document.getElementById("compose-content");
const composeCounter = document.getElementById("compose-counter");
const composeGalleryList = document.getElementById("compose-gallery-list");
const composeHiddenInputs = document.getElementById("compose-hidden-inputs");
const addUrlImage = document.getElementById("add-url-image");
const addFileImage = document.getElementById("add-file-image");
const addDrawImage = document.getElementById("add-draw-image");

function setModalVisible(modal, show) {
  if (!modal) return;
  modal.classList.toggle("hidden", !show);
  modal.setAttribute("aria-hidden", show ? "false" : "true");
}

function autoResizeCompose() {
  if (!composeContent) return;
  composeContent.style.height = "auto";
  const maxHeight = Math.min(Math.floor(window.innerHeight * 0.5), 352);
  composeContent.style.height = `${Math.min(composeContent.scrollHeight, maxHeight)}px`;
  composeContent.style.overflowY = composeContent.scrollHeight > maxHeight ? "auto" : "hidden";
}

function syncComposeCounter() {
  if (!composeContent || !composeCounter) return;
  const length = composeContent.value.length;
  const max = Number(composeContent.maxLength || 0);
  composeCounter.textContent = `${length} / ${max}`;
  composeCounter.classList.toggle("counter-warning", max - length <= 20 && length < max);
  composeCounter.classList.toggle("counter-limit", length >= max);
  autoResizeCompose();
}

function updateComposeButtonsState() {
  const disabled = composeItems.length >= maxImagesPerPost;
  [addUrlImage, addFileImage, addDrawImage].forEach((btn) => {
    if (btn) btn.disabled = disabled;
  });
}

function resetComposeDraft() {
  composeItems.splice(0, composeItems.length);
  redrawComposeList();
  if (composeHiddenInputs) composeHiddenInputs.textContent = "";
  if (composeContent) composeContent.value = "";
  if (typeof window.closeEmojiWcPopover === "function") window.closeEmojiWcPopover();
  syncComposeCounter();
}

function redrawComposeList() {
  if (!composeGalleryList) return;
  composeGalleryList.textContent = "";
  composeItems.forEach((item, idx) => {
    const row = document.createElement("div");
    row.className = "compose-item";
    row.textContent = item.kind === "url" ? `Ссылка: ${item.url}` : `Файл: ${item.file.name}`;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "Удалить";
    remove.addEventListener("click", () => {
      composeItems.splice(idx, 1);
      redrawComposeList();
    });
    row.appendChild(remove);
    composeGalleryList.appendChild(row);
  });
  updateComposeButtonsState();
}

window.addComposeGalleryItem = function addComposeGalleryItem(file) {
  if (!file || composeItems.length >= maxImagesPerPost) return;
  if (file.size > maxPostImageBytes) {
    window.alert("Файл слишком большой: максимум 300 KB.");
    return;
  }
  composeItems.push({ kind: "file", file });
  redrawComposeList();
};

if (openComposeModal && closeComposeModal) {
  openComposeModal.addEventListener("click", () => {
    resetComposeDraft();
    setModalVisible(composeModal, true);
    composeContent?.focus();
  });
  closeComposeModal.addEventListener("click", () => setModalVisible(composeModal, false));
}

if (composeModal) {
  composeModal.addEventListener("click", (e) => {
    if (e.target === composeModal) setModalVisible(composeModal, false);
  });
}

if (composeContent) {
  composeContent.addEventListener("input", syncComposeCounter);
  syncComposeCounter();
}

if (addUrlImage) {
  addUrlImage.addEventListener("click", () => {
    if (composeItems.length >= maxImagesPerPost) return;
    const url = window.prompt("Ссылка на изображение (http/https):", "");
    if (!url) return;
    const normalized = url.trim();
    if (!urlPattern.test(normalized)) {
      window.alert("Некорректный URL.");
      return;
    }
    composeItems.push({ kind: "url", url: normalized });
    redrawComposeList();
  });
}

if (addFileImage) {
  addFileImage.addEventListener("click", () => {
    if (composeItems.length >= maxImagesPerPost) return;
    const input = document.createElement("input");
    input.type = "file";
    input.accept = "image/*";
    input.onchange = () => {
      const file = input.files?.[0];
      if (file) window.addComposeGalleryItem(file);
    };
    input.click();
  });
}

if (addDrawImage) {
  addDrawImage.addEventListener("click", () => {
    if (composeItems.length >= maxImagesPerPost) return;
    if (typeof window.openPixelEditor === "function") {
      window.openPixelEditor({ target: "compose" });
    }
  });
}

if (composeForm) {
  composeForm.addEventListener("submit", (e) => {
    if (!composeContent) return;
    const len = composeContent.value.trim().length;
    const max = Number(composeContent.maxLength || 0);
    if (len === 0 || len > max) {
      e.preventDefault();
      return;
    }
    if (!composeHiddenInputs) return;
    composeHiddenInputs.textContent = "";
    const countInput = document.createElement("input");
    countInput.type = "hidden";
    countInput.name = "gallery_count";
    countInput.value = String(composeItems.length);
    composeHiddenInputs.appendChild(countInput);
    composeItems.forEach((item, index) => {
      const kind = document.createElement("input");
      kind.type = "hidden";
      kind.name = `gallery_slot_${index}_kind`;
      kind.value = item.kind;
      composeHiddenInputs.appendChild(kind);
      if (item.kind === "url") {
        const url = document.createElement("input");
        url.type = "hidden";
        url.name = `gallery_url_${index}`;
        url.value = item.url;
        composeHiddenInputs.appendChild(url);
      } else {
        const fileInput = document.createElement("input");
        fileInput.type = "file";
        fileInput.name = `gallery_file_${index}`;
        const dt = new DataTransfer();
        dt.items.add(item.file);
        fileInput.files = dt.files;
        fileInput.hidden = true;
        composeHiddenInputs.appendChild(fileInput);
      }
    });
  });
}

const lightbox = document.getElementById("lightbox");
const lightboxImage = document.getElementById("lightbox-image");
const lightboxPrev = document.getElementById("lightbox-prev");
const lightboxNext = document.getElementById("lightbox-next");
const lightboxClose = document.getElementById("lightbox-close");
const lightboxCounter = document.getElementById("lightbox-counter");
let lightboxItems = [];
let lightboxIndex = 0;

function renderLightbox() {
  if (!lightboxImage || lightboxItems.length === 0) return;
  const active = lightboxItems[lightboxIndex];
  lightboxImage.src = active.src;
  lightboxImage.classList.toggle("pixelated", Boolean(active.pixelated));
  if (!lightboxCounter) return;
  if (lightboxItems.length > 1) {
    lightboxCounter.classList.remove("hidden");
    lightboxCounter.textContent = `${lightboxIndex + 1} / ${lightboxItems.length}`;
  } else {
    lightboxCounter.classList.add("hidden");
  }
}

function closeLightbox() {
  setModalVisible(lightbox, false);
  document.body.style.overflow = "";
}

for (const img of document.querySelectorAll(".gallery-image")) {
  img.addEventListener("click", () => {
    const siblings = [...img.closest(".gallery").querySelectorAll(".gallery-image")];
    lightboxItems = siblings.map((node) => ({ src: node.src, pixelated: node.classList.contains("lightbox-pixel") }));
    lightboxIndex = siblings.indexOf(img);
    renderLightbox();
    setModalVisible(lightbox, true);
    document.body.style.overflow = "hidden";
  });
}

if (lightbox) {
  lightbox.addEventListener("click", (e) => {
    if (e.target === lightbox) closeLightbox();
  });
}
if (lightboxClose) lightboxClose.addEventListener("click", closeLightbox);
if (lightboxPrev) lightboxPrev.addEventListener("click", () => { lightboxIndex = (lightboxIndex - 1 + lightboxItems.length) % lightboxItems.length; renderLightbox(); });
if (lightboxNext) lightboxNext.addEventListener("click", () => { lightboxIndex = (lightboxIndex + 1) % lightboxItems.length; renderLightbox(); });
window.addEventListener("keydown", (e) => {
  const editorOpen = Boolean(document.getElementById("pixel-editor-modal") && !document.getElementById("pixel-editor-modal").classList.contains("hidden"));
  if (e.key === "Escape" && lightbox && !lightbox.classList.contains("hidden")) closeLightbox();
  if (e.key === "Escape" && composeModal && !composeModal.classList.contains("hidden") && !editorOpen) setModalVisible(composeModal, false);
  if (lightbox && !lightbox.classList.contains("hidden")) {
    if (e.key === "ArrowLeft") {
      lightboxIndex = (lightboxIndex - 1 + lightboxItems.length) % lightboxItems.length;
      renderLightbox();
    } else if (e.key === "ArrowRight") {
      lightboxIndex = (lightboxIndex + 1) % lightboxItems.length;
      renderLightbox();
    }
  }
});

for (const form of document.querySelectorAll("form[data-confirm]")) {
  form.addEventListener("submit", (e) => {
    if (!window.confirm(form.dataset.confirm)) {
      e.preventDefault();
    }
  });
}

for (const form of document.querySelectorAll(".like-form")) {
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const button = form.querySelector("button");
    if (button?.disabled) return;
    if (button) button.disabled = true;
    const article = form.closest(".post");
    const postId = article?.dataset.postId;
    if (!postId) {
      if (button) button.disabled = false;
      return;
    }
    try {
      const res = await fetch(`/api/posts/${postId}/like`, { method: "POST" });
      if (!res.ok) throw new Error("request failed");
      const data = await res.json();
      if (data.ok) {
        const count = form.querySelector(".like-count");
        if (count) count.textContent = String(data.likes);
        if (button) {
          button.classList.toggle("is-active", Boolean(data.liked));
          button.setAttribute("aria-label", data.liked ? "Убрать лайк" : "Поставить лайк");
        }
      }
    } catch {
      form.submit();
      return;
    } finally {
      if (button) button.disabled = false;
    }
  });
}

for (const btn of document.querySelectorAll(".action-btn[data-action='comment']")) {
  btn.addEventListener("click", () => {
    const post = btn.closest(".post");
    const comments = post?.querySelector(".post-comments");
    if (!comments) return;
    const isOpen = !comments.classList.contains("hidden");
    comments.classList.toggle("hidden", isOpen);
    btn.classList.toggle("is-active", !isOpen);
    btn.setAttribute("aria-expanded", isOpen ? "false" : "true");
  });
}
