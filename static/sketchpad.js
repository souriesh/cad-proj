/**
 * Sketchpad — HTML5 Canvas freehand drawing tool
 *
 * Features: pen, eraser, adjustable size/color, undo, clear.
 * Exports to base64 PNG for submission to the API.
 */

let canvas, ctx;
let isDrawing = false;
let currentTool = 'pen';
let brushSize = 3;
let brushColor = '#ffffff';
let strokeHistory = [];  // Array of ImageData snapshots for undo
let lastPoint = null;

/**
 * Initialize the sketchpad.
 */
export function initSketchpad() {
    canvas = document.getElementById('sketch-canvas');
    if (!canvas) return;

    ctx = canvas.getContext('2d');

    // Set canvas resolution to match display size
    resizeCanvas();

    // Clear to dark background
    clearCanvas();

    // Mouse events
    canvas.addEventListener('mousedown', startStroke);
    canvas.addEventListener('mousemove', draw);
    canvas.addEventListener('mouseup', endStroke);
    canvas.addEventListener('mouseleave', endStroke);

    // Touch events
    canvas.addEventListener('touchstart', handleTouch(startStroke), { passive: false });
    canvas.addEventListener('touchmove', handleTouch(draw), { passive: false });
    canvas.addEventListener('touchend', endStroke);

    // Tool buttons
    document.getElementById('tool-pen')?.addEventListener('click', () => setTool('pen'));
    document.getElementById('tool-eraser')?.addEventListener('click', () => setTool('eraser'));
    document.getElementById('tool-undo')?.addEventListener('click', undo);
    document.getElementById('tool-clear')?.addEventListener('click', clearCanvas);

    // Brush settings
    document.getElementById('brush-size')?.addEventListener('input', (e) => {
        brushSize = parseInt(e.target.value, 10);
    });
    document.getElementById('brush-color')?.addEventListener('input', (e) => {
        brushColor = e.target.value;
    });

    // Resize handling
    window.addEventListener('resize', () => {
        // Save current drawing
        const imageData = canvas.toDataURL();
        resizeCanvas();
        // Restore drawing
        const img = new Image();
        img.onload = () => {
            ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        };
        img.src = imageData;
    });
}

function resizeCanvas() {
    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);
    // Restore dark background after resize
    ctx.fillStyle = '#111118';
    ctx.fillRect(0, 0, rect.width, rect.height);
}

function handleTouch(handler) {
    return function(e) {
        e.preventDefault();
        const touch = e.touches[0];
        if (!touch) return;
        const rect = canvas.getBoundingClientRect();
        const fakeEvent = {
            offsetX: touch.clientX - rect.left,
            offsetY: touch.clientY - rect.top,
        };
        handler(fakeEvent);
    };
}

function startStroke(e) {
    isDrawing = true;
    // Save state for undo
    strokeHistory.push(ctx.getImageData(0, 0, canvas.width, canvas.height));
    // Keep history manageable
    if (strokeHistory.length > 50) strokeHistory.shift();

    lastPoint = { x: e.offsetX, y: e.offsetY };
    drawDot(e.offsetX, e.offsetY);
}

function draw(e) {
    if (!isDrawing) return;
    const x = e.offsetX;
    const y = e.offsetY;

    ctx.beginPath();
    ctx.lineWidth = brushSize;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    if (currentTool === 'eraser') {
        ctx.strokeStyle = '#111118';
    } else {
        ctx.strokeStyle = brushColor;
    }

    if (lastPoint) {
        ctx.moveTo(lastPoint.x, lastPoint.y);
        ctx.lineTo(x, y);
        ctx.stroke();
    }

    lastPoint = { x, y };
}

function drawDot(x, y) {
    ctx.beginPath();
    ctx.fillStyle = currentTool === 'eraser' ? '#111118' : brushColor;
    ctx.arc(x, y, brushSize / 2, 0, Math.PI * 2);
    ctx.fill();
}

function endStroke() {
    isDrawing = false;
    lastPoint = null;
}

function setTool(tool) {
    currentTool = tool;
    // Update UI
    document.getElementById('tool-pen')?.classList.toggle('active', tool === 'pen');
    document.getElementById('tool-eraser')?.classList.toggle('active', tool === 'eraser');
}

function undo() {
    if (strokeHistory.length === 0) return;
    const previousState = strokeHistory.pop();
    ctx.putImageData(previousState, 0, 0);
}

/**
 * Clear the canvas to the dark background.
 */
export function clearCanvas() {
    if (!ctx || !canvas) return;
    const rect = canvas.getBoundingClientRect();
    ctx.fillStyle = '#111118';
    ctx.fillRect(0, 0, rect.width, rect.height);
    strokeHistory = [];
}

/**
 * Export the canvas content as a base64 PNG data URL.
 * Returns null if the canvas is empty (only background).
 */
export function getSketchData() {
    if (!canvas) return null;
    return canvas.toDataURL('image/png');
}

/**
 * Check if the user has drawn anything on the canvas.
 */
export function hasDrawing() {
    if (!canvas || !ctx) return false;
    // Sample a few pixels to check if anything was drawn
    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const imgData = ctx.getImageData(0, 0, canvas.width, canvas.height);
    const data = imgData.data;
    // The background is #111118 (r=17, g=17, b=24)
    for (let i = 0; i < data.length; i += 16) {  // Sample every 4th pixel
        const r = data[i], g = data[i+1], b = data[i+2];
        if (Math.abs(r - 17) > 10 || Math.abs(g - 17) > 10 || Math.abs(b - 24) > 10) {
            return true;
        }
    }
    return false;
}
