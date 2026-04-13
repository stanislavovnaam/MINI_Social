(() => {
  const AVATAR_GRID_SIZE = 8;
  const COMPOSE_GRID_SIZE = 8;
  const DRAW_CANVAS_SIZE = 320;

  const modal = document.getElementById("pixel-editor-modal");
  const title = document.getElementById("pixel-editor-title");
  const canvas = document.getElementById("pixel-editor-canvas");
  const previewCanvas = document.getElementById("pixel-preview-canvas");
  const colorInput = document.getElementById("pixel-color");
  const brushSizeInput = document.getElementById("pixel-brush-size");
  const brushSizeValue = document.getElementById("pixel-brush-size-value");
  const penBtn = document.getElementById("pixel-pen");
  const eraserBtn = document.getElementById("pixel-eraser");
  const fillBtn = document.getElementById("pixel-fill");
  const pickBtn = document.getElementById("pixel-pick");
  const undoBtn = document.getElementById("pixel-undo");
  const redoBtn = document.getElementById("pixel-redo");
  const clearBtn = document.getElementById("pixel-clear");
  const saveBtn = document.getElementById("pixel-save");
  const closeBtn = document.getElementById("pixel-close");
  const openAvatarEditor = document.getElementById("open-avatar-editor");
  const avatarInput = document.getElementById("avatar-upload-input");

  if (!modal || !canvas) return;

  canvas.width = DRAW_CANVAS_SIZE;
  canvas.height = DRAW_CANVAS_SIZE;

  const ctx = canvas.getContext("2d");
  const previewCtx = previewCanvas?.getContext("2d");
  const grid = Array.from({ length: COMPOSE_GRID_SIZE }, () => Array.from({ length: COMPOSE_GRID_SIZE }, () => null));
  let activeTool = "pen";
  let target = "compose";
  let gridSize = COMPOSE_GRID_SIZE;
  let cellSize = DRAW_CANVAS_SIZE / gridSize;
  let brushSize = 1;
  let isDrawing = false;
  const history = [];
  const redoStack = [];
  let composeBuffer = null;
  const toolButtons = { pen: penBtn, eraser: eraserBtn, fill: fillBtn, pick: pickBtn };

  function setModal(show) {
    modal.classList.toggle("hidden", !show);
    modal.setAttribute("aria-hidden", show ? "false" : "true");
  }

  function cloneGrid() {
    return grid.map((row) => row.slice());
  }

  function restoreGrid(snapshot) {
    for (let y = 0; y < gridSize; y += 1) {
      for (let x = 0; x < gridSize; x += 1) {
        grid[y][x] = snapshot[y][x];
      }
    }
  }

  function pushHistory() {
    history.push(cloneGrid());
    if (history.length > 60) history.shift();
    redoStack.length = 0;
  }

  function setTool(name) {
    activeTool = name;
    Object.entries(toolButtons).forEach(([key, btn]) => {
      if (btn) btn.classList.toggle("tool-active", key === name);
    });
  }

  function updatePreview() {
    if (!previewCtx) return;
    previewCtx.clearRect(0, 0, 80, 80);
    const previewCell = 80 / gridSize;
    for (let y = 0; y < gridSize; y += 1) {
      for (let x = 0; x < gridSize; x += 1) {
        if (grid[y][x]) {
          previewCtx.fillStyle = grid[y][x];
          previewCtx.fillRect(x * previewCell, y * previewCell, previewCell, previewCell);
        }
      }
    }
  }

  function syncBrushSizeLabel() {
    if (brushSizeValue) brushSizeValue.textContent = `${brushSize}px`;
  }

  function redraw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (let y = 0; y < gridSize; y += 1) {
      for (let x = 0; x < gridSize; x += 1) {
        ctx.fillStyle = grid[y][x] || "rgba(255,255,255,0)";
        ctx.fillRect(x * cellSize, y * cellSize, cellSize, cellSize);
        ctx.strokeStyle = "#555";
        ctx.strokeRect(x * cellSize, y * cellSize, cellSize, cellSize);
      }
    }
    updatePreview();
  }

  function clear() {
    pushHistory();
    for (let y = 0; y < gridSize; y += 1) {
      for (let x = 0; x < gridSize; x += 1) {
        grid[y][x] = null;
      }
    }
    redraw();
  }

  function getCellFromEvent(e) {
    const rect = canvas.getBoundingClientRect();
    const x = Math.floor((e.clientX - rect.left) / cellSize);
    const y = Math.floor((e.clientY - rect.top) / cellSize);
    if (x < 0 || x >= gridSize || y < 0 || y >= gridSize) return null;
    return { x, y };
  }

  function floodFill(x, y, nextColor) {
    const source = grid[y][x];
    if (source === nextColor) return;
    const stack = [[x, y]];
    while (stack.length > 0) {
      const [cx, cy] = stack.pop();
      if (cx < 0 || cx >= gridSize || cy < 0 || cy >= gridSize) continue;
      if (grid[cy][cx] !== source) continue;
      grid[cy][cx] = nextColor;
      stack.push([cx + 1, cy], [cx - 1, cy], [cx, cy + 1], [cx, cy - 1]);
    }
  }

  function applyToolAt(x, y) {
    const radius = Math.floor((brushSize - 1) / 2);
    const startX = Math.max(0, x - radius);
    const endX = Math.min(gridSize - 1, x + radius);
    const startY = Math.max(0, y - radius);
    const endY = Math.min(gridSize - 1, y + radius);

    if (activeTool === "pen") {
      for (let iy = startY; iy <= endY; iy += 1) {
        for (let ix = startX; ix <= endX; ix += 1) {
          grid[iy][ix] = colorInput.value;
        }
      }
    } else if (activeTool === "eraser") {
      for (let iy = startY; iy <= endY; iy += 1) {
        for (let ix = startX; ix <= endX; ix += 1) {
          grid[iy][ix] = null;
        }
      }
    } else if (activeTool === "fill") {
      floodFill(x, y, colorInput.value);
    } else if (activeTool === "pick") {
      if (grid[y][x]) colorInput.value = grid[y][x];
      setTool("pen");
    }
    redraw();
  }

  function tryPaintFromEvent(e) {
    const cell = getCellFromEvent(e);
    if (!cell) return;
    applyToolAt(cell.x, cell.y);
  }

  async function loadImageIntoGrid(src) {
    const img = await new Promise((resolve, reject) => {
      const i = new Image();
      i.crossOrigin = "anonymous";
      i.onload = () => resolve(i);
      i.onerror = reject;
      i.src = src;
    });
    const off = document.createElement("canvas");
    off.width = gridSize;
    off.height = gridSize;
    const offCtx = off.getContext("2d");
    offCtx.clearRect(0, 0, gridSize, gridSize);
    offCtx.drawImage(img, 0, 0, gridSize, gridSize);
    const pixels = offCtx.getImageData(0, 0, gridSize, gridSize).data;
    for (let y = 0; y < gridSize; y += 1) {
      for (let x = 0; x < gridSize; x += 1) {
        const idx = (y * gridSize + x) * 4;
        const alpha = pixels[idx + 3];
        if (alpha < 8) {
          grid[y][x] = null;
          continue;
        }
        const r = pixels[idx].toString(16).padStart(2, "0");
        const g = pixels[idx + 1].toString(16).padStart(2, "0");
        const b = pixels[idx + 2].toString(16).padStart(2, "0");
        grid[y][x] = `#${r}${g}${b}`;
      }
    }
    redraw();
  }

  function exportPng(callback) {
    const off = document.createElement("canvas");
    off.width = gridSize;
    off.height = gridSize;
    const offCtx = off.getContext("2d");
    for (let y = 0; y < gridSize; y += 1) {
      for (let x = 0; x < gridSize; x += 1) {
        if (grid[y][x]) {
          offCtx.fillStyle = grid[y][x];
          offCtx.fillRect(x, y, 1, 1);
        }
      }
    }
    off.toBlob((blob) => {
      if (!blob) return;
      callback(blob);
    }, "image/png");
  }

  canvas.addEventListener("pointerdown", (e) => {
    canvas.setPointerCapture(e.pointerId);
    pushHistory();
    isDrawing = true;
    tryPaintFromEvent(e);
    if (activeTool === "fill" || activeTool === "pick") {
      isDrawing = false;
    }
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!isDrawing) return;
    if (activeTool !== "pen" && activeTool !== "eraser") return;
    tryPaintFromEvent(e);
  });
  window.addEventListener("pointerup", () => {
    isDrawing = false;
  });
  brushSizeInput?.addEventListener("input", () => {
    brushSize = Number(brushSizeInput.value || 1);
    syncBrushSizeLabel();
  });

  penBtn?.addEventListener("click", () => setTool("pen"));
  eraserBtn?.addEventListener("click", () => setTool("eraser"));
  fillBtn?.addEventListener("click", () => setTool("fill"));
  pickBtn?.addEventListener("click", () => setTool("pick"));
  undoBtn?.addEventListener("click", () => {
    if (history.length === 0) return;
    redoStack.push(cloneGrid());
    const snapshot = history.pop();
    restoreGrid(snapshot);
    redraw();
  });
  redoBtn?.addEventListener("click", () => {
    if (redoStack.length === 0) return;
    history.push(cloneGrid());
    const snapshot = redoStack.pop();
    restoreGrid(snapshot);
    redraw();
  });
  clearBtn?.addEventListener("click", clear);
  closeBtn?.addEventListener("click", () => setModal(false));

  saveBtn?.addEventListener("click", () => {
    if (target === "compose") composeBuffer = cloneGrid();
    exportPng((blob) => {
      const file = new File([blob], "pixel.png", { type: "image/png" });
      if (target === "avatar" && avatarInput) {
        const dt = new DataTransfer();
        dt.items.add(file);
        avatarInput.files = dt.files;
        avatarInput.form?.submit();
      } else if (typeof window.addComposeGalleryItem === "function") {
        window.addComposeGalleryItem(file);
      }
      setModal(false);
    });
  });

  if (openAvatarEditor) {
    openAvatarEditor.addEventListener("click", () => window.openPixelEditor({ target: "avatar" }));
  }

  window.openPixelEditor = function openPixelEditor(options = { target: "compose" }) {
    target = options.target === "avatar" ? "avatar" : "compose";
    gridSize = target === "avatar" ? AVATAR_GRID_SIZE : COMPOSE_GRID_SIZE;
    cellSize = DRAW_CANVAS_SIZE / gridSize;
    if (title) {
      title.textContent = `Пиксель-редактор ${gridSize}x${gridSize}`;
    }
    for (let y = 0; y < COMPOSE_GRID_SIZE; y += 1) {
      for (let x = 0; x < COMPOSE_GRID_SIZE; x += 1) {
        grid[y][x] = target === "compose" && composeBuffer ? composeBuffer[y][x] : null;
      }
    }
    history.length = 0;
    redoStack.length = 0;
    brushSize = Number(brushSizeInput?.value || 1);
    syncBrushSizeLabel();
    setTool("pen");
    redraw();
    if (target === "avatar") {
      const currentAvatar = document.querySelector(".avatar");
      if (currentAvatar?.getAttribute("src")) {
        loadImageIntoGrid(currentAvatar.getAttribute("src")).catch(() => {});
      }
    }
    setModal(true);
  };
})();
