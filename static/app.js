/**
 * Main Application Logic — CAD Forge
 *
 * Handles prompt submission, history management, image upload,
 * tab switching, RAG ingestion, and pipeline orchestration.
 */

import { initViewer, loadSTL, clearViewer } from './viewer.js';
import { initSketchpad, getSketchData, hasDrawing, clearCanvas } from './sketchpad.js';

// ---- State ----
let isGenerating = false;
let activeTab = 'draw';   // 'draw' | 'upload' | 'none'
let uploadedImageData = null;  // base64 string of uploaded image
let activeHistoryId = null;

// ---- DOM Elements ----
const promptInput = document.getElementById('prompt-input');
const btnSend = document.getElementById('btn-send');
const btnNewChat = document.getElementById('btn-new-chat');
const historyList = document.getElementById('history-list');
const heroSection = document.getElementById('hero-section');
const pipelineStatus = document.getElementById('pipeline-status');
const resultsArea = document.getElementById('results-area');
const resultCode = document.getElementById('result-code');
const resultCodeCard = document.getElementById('result-code-card');
const resultError = document.getElementById('result-error');
const resultErrorCard = document.getElementById('result-error-card');
const globalError = document.getElementById('global-error');
const globalErrorMessage = document.getElementById('global-error-message');
const btnCloseError = document.getElementById('btn-close-error');

// Upload elements
const uploadZone = document.getElementById('upload-zone');
const fileInput = document.getElementById('file-input');
const uploadPreview = document.getElementById('upload-preview');
const previewImage = document.getElementById('preview-image');
const btnRemoveUpload = document.getElementById('btn-remove-upload');

// Download & Upload Model buttons
const btnDownloadStl = document.getElementById('btn-download-stl');
const btnDownloadStep = document.getElementById('btn-download-step');
const btnUploadModel = document.getElementById('btn-upload-model');
const modelUploadInput = document.getElementById('model-upload-input');

// RAG elements
const ragCount = document.getElementById('rag-count');
const btnRagIngest = document.getElementById('btn-rag-ingest');
const btnRagSearch = document.getElementById('btn-rag-search');
const ragModal = document.getElementById('rag-modal');
const ragSearchModal = document.getElementById('rag-search-modal');
const btnRagModalClose = document.getElementById('btn-rag-modal-close');
const btnRagSearchClose = document.getElementById('btn-rag-search-close');
const btnStartIngest = document.getElementById('btn-start-ingest');
const btnRunRagSearch = document.getElementById('btn-run-rag-search');
const ragSearchQuery = document.getElementById('rag-search-query');
const ragSearchResults = document.getElementById('rag-search-results');
const ingestMaxRows = document.getElementById('ingest-max-rows');
const ingestProgress = document.getElementById('ingest-progress');
const ingestProgressFill = document.getElementById('ingest-progress-fill');
const ingestProgressText = document.getElementById('ingest-progress-text');

const btnCopyCode = document.getElementById('btn-copy-code');

// Settings Elements
const settingsModal = document.getElementById('settings-modal');
const btnSettings = document.getElementById('btn-settings');
const btnSettingsClose = document.getElementById('btn-settings-close');
const btnSettingsSave = document.getElementById('btn-settings-save');
const inputProvider = document.getElementById('settings-provider');
const inputModel = document.getElementById('settings-model');
const inputApiKey = document.getElementById('settings-api-key');
const settingsApiGroup = document.getElementById('settings-api-group');

// Debug Elements
const debugJson = document.getElementById('debug-json');
const debugCodeLog = document.getElementById('debug-code-log');

// ---- Current file paths ----
let currentStlPath = null;
let currentStepPath = null;

// ---- Settings ----
let modelConfig = { provider: 'ollama', model: '', api_key: '' };

// ================================================================
// Initialization
// ================================================================

document.addEventListener('DOMContentLoaded', () => {
    loadSettings();
    initViewer();
    initSketchpad();
    setupEventListeners();
    loadHistory();
    checkRagStatus();
});

function setupEventListeners() {
    // Send / submit
    btnSend.addEventListener('click', handleGenerate);
    promptInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleGenerate();
        }
    });

    // Auto-resize textarea
    promptInput.addEventListener('input', () => {
        promptInput.style.height = 'auto';
        promptInput.style.height = Math.min(promptInput.scrollHeight, 120) + 'px';
    });

    // New chat
    btnNewChat.addEventListener('click', resetToNew);

    // Tab switching
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });

    // Upload zone
    uploadZone?.addEventListener('click', () => fileInput.click());
    fileInput?.addEventListener('change', handleFileSelect);

    // Drag & drop
    uploadZone?.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.classList.add('drag-over');
    });
    uploadZone?.addEventListener('dragleave', () => {
        uploadZone.classList.remove('drag-over');
    });
    uploadZone?.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('drag-over');
        const files = e.dataTransfer.files;
        if (files.length > 0) processUploadedFile(files[0]);
    });

    // Remove upload
    btnRemoveUpload?.addEventListener('click', removeUploadedImage);

    btnCloseError?.addEventListener('click', hideError);
    btnDownloadStl?.addEventListener('click', () => downloadFile(currentStlPath, 'model.stl'));
    btnDownloadStep?.addEventListener('click', () => downloadFile(currentStepPath, 'model.step'));

    btnUploadModel?.addEventListener('click', () => modelUploadInput.click());
    modelUploadInput?.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file) {
            const blobUrl = URL.createObjectURL(file);
            loadSTL(blobUrl);
            currentStlPath = null; // Manual upload, no server path
            btnDownloadStl.disabled = true;
        }
    });

    // Copy code
    btnCopyCode?.addEventListener('click', () => {
        const code = resultCode.textContent;
        navigator.clipboard.writeText(code).then(() => {
            btnCopyCode.innerHTML = '<span style="font-size:11px;color:var(--success)">Copied!</span>';
            setTimeout(() => {
                btnCopyCode.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 01-2-2V4a2 2 0 012-2h9a2 2 0 012 2v1"/></svg>`;
            }, 2000);
        });
    });

    // RAG modal
    btnRagIngest?.addEventListener('click', () => ragModal.classList.remove('hidden'));
    btnRagModalClose?.addEventListener('click', () => ragModal.classList.add('hidden'));
    btnStartIngest?.addEventListener('click', startIngestion);
    ragModal?.addEventListener('click', (e) => {
        if (e.target === ragModal) ragModal.classList.add('hidden');
    });

    // RAG Search Modal
    btnRagSearch?.addEventListener('click', () => ragSearchModal.classList.remove('hidden'));
    btnRagSearchClose?.addEventListener('click', () => ragSearchModal.classList.add('hidden'));
    ragSearchModal?.addEventListener('click', (e) => {
        if (e.target === ragSearchModal) ragSearchModal.classList.add('hidden');
    });
    btnRunRagSearch?.addEventListener('click', runRagSearch);
    ragSearchQuery?.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') runRagSearch();
    });

    // Settings Modal
    btnSettings?.addEventListener('click', () => settingsModal.classList.remove('hidden'));
    btnSettingsClose?.addEventListener('click', () => settingsModal.classList.add('hidden'));
    
    // Auto-hide API key field if ollama
    inputProvider?.addEventListener('change', (e) => {
        if (e.target.value === 'ollama') {
            settingsApiGroup.classList.add('hidden');
        } else {
            settingsApiGroup.classList.remove('hidden');
        }
    });

    btnSettingsSave?.addEventListener('click', () => {
        modelConfig = {
            provider: inputProvider.value,
            model: inputModel.value.trim(),
            api_key: inputApiKey.value.trim()
        };
        localStorage.setItem('cadforge_model_config', JSON.stringify(modelConfig));
        settingsModal.classList.add('hidden');
    });
}

// ================================================================
// Settings Management
// ================================================================

function loadSettings() {
    const saved = localStorage.getItem('cadforge_model_config');
    if (saved) {
        try {
            modelConfig = JSON.parse(saved);
        } catch (e) {
            console.error(e);
        }
    }
    
    if (inputProvider) {
        inputProvider.value = modelConfig.provider || 'ollama';
        inputModel.value = modelConfig.model || '';
        inputApiKey.value = modelConfig.api_key || '';
        
        if (modelConfig.provider === 'ollama' || !modelConfig.provider) {
            settingsApiGroup?.classList.add('hidden');
        } else {
            settingsApiGroup?.classList.remove('hidden');
        }
    }
}

// ================================================================
// Tab Switching
// ================================================================

function switchTab(tab) {
    activeTab = tab;
    document.querySelectorAll('.tab-btn').forEach(b => {
        b.classList.toggle('active', b.dataset.tab === tab);
    });
    document.querySelectorAll('.input-tab-content').forEach(c => {
        c.classList.remove('active');
    });

    if (tab === 'draw') {
        document.getElementById('content-draw')?.classList.add('active');
    } else if (tab === 'upload') {
        document.getElementById('content-upload')?.classList.add('active');
    }
    // 'none' — no content shown
}

// ================================================================
// File Upload
// ================================================================

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) processUploadedFile(file);
}

function processUploadedFile(file) {
    if (!file.type.startsWith('image/')) {
        alert('Please upload an image file.');
        return;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
        uploadedImageData = e.target.result;
        previewImage.src = uploadedImageData;
        uploadZone.classList.add('hidden');
        uploadPreview.classList.remove('hidden');
    };
    reader.readAsDataURL(file);
}

function removeUploadedImage() {
    uploadedImageData = null;
    previewImage.src = '';
    uploadZone.classList.remove('hidden');
    uploadPreview.classList.add('hidden');
    fileInput.value = '';
}

// ================================================================
// Generation Pipeline
// ================================================================

async function handleGenerate() {
    const prompt = promptInput.value.trim();
    if (!prompt || isGenerating) return;

    isGenerating = true;
    btnSend.disabled = true;
    hideError();

    // Collect image data
    let sketchData = null;
    let uploadedImage = null;

    if (activeTab === 'draw' && hasDrawing()) {
        sketchData = getSketchData();
    } else if (activeTab === 'upload' && uploadedImageData) {
        uploadedImage = uploadedImageData;
    }

    // Show pipeline status
    heroSection.classList.add('hidden');
    resultsArea.classList.add('hidden');
    pipelineStatus.classList.remove('hidden');
    clearViewer();
    setStepActive('reasoning');

    try {
        const response = await fetch('/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                prompt: prompt,
                sketch_data: sketchData,
                uploaded_image: uploadedImage,
                model_config: modelConfig,
            }),
        });

        const data = await response.json();

        if (!response.ok) {
            const errorMsg = data.detail || data.error_message || `Server error: ${response.statusText}`;
            showError(errorMsg);
            pipelineStatus.classList.add('hidden');
            
            // Still reload history to show the "failed" item
            await loadHistory();
            return;
        }

        // Show results
        pipelineStatus.classList.add('hidden');
        showResults(data);

        // Reload history
        await loadHistory();

        // Select this item in history
        if (data.id) {
            activeHistoryId = data.id;
            highlightHistoryItem(data.id);
        }

    } catch (err) {
        pipelineStatus.classList.add('hidden');
        showError(`Network error: ${err.message}`);
    } finally {
        isGenerating = false;
        btnSend.disabled = false;
    }
}

function showResults(data) {
    resultsArea.classList.remove('hidden');

    // Debug View
    if (data.json_spec) {
        try {
            const parsed = JSON.parse(data.json_spec);
            debugJson.textContent = JSON.stringify(parsed, null, 2);
        } catch (e) {
            debugJson.textContent = data.json_spec;
        }
    } else {
        debugJson.textContent = 'None';
    }

    if (data.debug_log) {
        try {
            const logs = JSON.parse(data.debug_log);
            debugCodeLog.innerHTML = logs.map(log => `
                <div class="log-item">
                    <h5>Attempt ${log.attempt} ${log.success ? '<span style="color:var(--success)">(Success)</span>' : '<span style="color:var(--error)">(Failed)</span>'}</h5>
                    <pre><code>${escapeHtml(log.code_generated)}</code></pre>
                    ${log.error ? `<div class="log-error">${escapeHtml(log.error)}</div>` : ''}
                </div>
            `).join('');
        } catch (e) {
            debugCodeLog.innerHTML = `<p>Error parsing logs.</p>`;
        }
    } else {
        debugCodeLog.innerHTML = `<p>No logs available.</p>`;
    }

    // Code
    if (data.cadquery_code) {
        resultCode.textContent = data.cadquery_code;
        resultCodeCard.classList.remove('hidden');
    } else {
        resultCodeCard.classList.add('hidden');
    }

    // Error
    if (data.status === 'failed' && data.error_message) {
        showError(data.error_message);
    }

    // 3D Viewer
    if (data.stl_path) {
        currentStlPath = data.stl_path;
        currentStepPath = data.step_path;
        loadSTL(data.stl_path);
        btnDownloadStl.disabled = false;
        btnDownloadStep.disabled = false;
    } else {
        currentStlPath = null;
        currentStepPath = null;
        btnDownloadStl.disabled = true;
        btnDownloadStep.disabled = true;
    }
}

// ================================================================
// Pipeline Status Animation
// ================================================================

function setStepActive(stepName) {
    const steps = document.querySelectorAll('.status-step');
    const order = ['reasoning', 'generating', 'executing'];
    const activeIdx = order.indexOf(stepName);

    steps.forEach(step => {
        const idx = order.indexOf(step.dataset.step);
        step.classList.remove('active', 'done');
        if (idx < activeIdx) {
            step.classList.add('done');
        } else if (idx === activeIdx) {
            step.classList.add('active');
        }
    });

    // Simulate progress through stages by polling could be added here
    // For now, we animate optimistically
    if (stepName === 'reasoning') {
        setTimeout(() => { if (isGenerating) setStepActive('generating'); }, 3000);
    } else if (stepName === 'generating') {
        setTimeout(() => { if (isGenerating) setStepActive('executing'); }, 5000);
    }
}

// ================================================================
// History Management
// ================================================================

async function loadHistory() {
    try {
        const response = await fetch('/api/history');
        const data = await response.json();
        renderHistory(data);
    } catch (err) {
        console.error('Failed to load history:', err);
    }
}

function renderHistory(items) {
    if (!items || items.length === 0) {
        historyList.innerHTML = `
            <div class="history-empty">
                <p>No generations yet.</p>
                <p class="text-muted">Describe a 3D model to get started.</p>
            </div>`;
        return;
    }

    historyList.innerHTML = items.map(item => `
        <div class="history-item ${item.id === activeHistoryId ? 'active' : ''}"
             data-id="${item.id}" onclick="window._selectHistory('${item.id}')">
            <div class="h-prompt">${escapeHtml(item.prompt)}</div>
            <div class="h-meta">
                <span class="h-status ${item.status}">
                    <span class="dot"></span>
                    ${item.status}
                </span>
                <span>${formatTime(item.created_at)}</span>
            </div>
            <button class="btn-delete" onclick="event.stopPropagation(); window._deleteHistory('${item.id}')" title="Delete">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
                </svg>
            </button>
        </div>
    `).join('');
}

function highlightHistoryItem(id) {
    document.querySelectorAll('.history-item').forEach(el => {
        el.classList.toggle('active', el.dataset.id === id);
    });
}

// Global handlers for inline onclick
window._selectHistory = async function(id) {
    activeHistoryId = id;
    highlightHistoryItem(id);

    try {
        const response = await fetch(`/api/history/${id}`);
        const data = await response.json();

        heroSection.classList.add('hidden');
        pipelineStatus.classList.add('hidden');
        showResults(data);

        // Set prompt text
        promptInput.value = data.prompt || '';
        promptInput.style.height = 'auto';
        promptInput.style.height = Math.min(promptInput.scrollHeight, 120) + 'px';

    } catch (err) {
        console.error('Failed to load generation:', err);
    }
};

window._deleteHistory = async function(id) {
    try {
        await fetch(`/api/history/${id}`, { method: 'DELETE' });
        if (activeHistoryId === id) {
            resetToNew();
        }
        await loadHistory();
    } catch (err) {
        console.error('Failed to delete:', err);
    }
};

function resetToNew() {
    activeHistoryId = null;
    promptInput.value = '';
    promptInput.style.height = 'auto';
    heroSection.classList.remove('hidden');
    pipelineStatus.classList.add('hidden');
    resultsArea.classList.add('hidden');
    clearViewer();
    clearCanvas();
    removeUploadedImage();
    currentStlPath = null;
    currentStepPath = null;
    btnDownloadStl.disabled = true;
    btnDownloadStep.disabled = true;
    highlightHistoryItem(null);
}

// ================================================================
// RAG Ingestion
// ================================================================

async function checkRagStatus() {
    try {
        const response = await fetch('/api/rag/status');
        const data = await response.json();
        ragCount.textContent = `${(data.collection_count || 0).toLocaleString()} docs`;

        if (data.running) {
            btnRagIngest.textContent = 'Running...';
            btnRagIngest.disabled = true;
            // Poll again
            setTimeout(checkRagStatus, 3000);
        } else {
            btnRagIngest.textContent = 'Ingest';
            btnRagIngest.disabled = false;
        }
    } catch (err) {
        ragCount.textContent = 'offline';
    }
}

async function startIngestion() {
    const maxRows = ingestMaxRows.value ? parseInt(ingestMaxRows.value, 10) : null;

    ingestProgress.classList.remove('hidden');
    ingestProgressFill.classList.add('indeterminate');
    ingestProgressText.textContent = 'Ingesting dataset...';
    btnStartIngest.disabled = true;

    try {
        await fetch('/api/rag/ingest', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ max_rows: maxRows }),
        });

        // Poll for completion
        pollIngestion();

    } catch (err) {
        ingestProgressText.textContent = `Error: ${err.message}`;
        ingestProgressFill.classList.remove('indeterminate');
        btnStartIngest.disabled = false;
    }
}

async function pollIngestion() {
    try {
        const response = await fetch('/api/rag/status');
        const data = await response.json();

        ragCount.textContent = `${(data.collection_count || 0).toLocaleString()} docs`;

        if (data.running) {
            ingestProgressText.textContent = `Ingesting... (${(data.collection_count || 0).toLocaleString()} docs so far)`;
            setTimeout(pollIngestion, 2000);
        } else {
            ingestProgressFill.classList.remove('indeterminate');

            if (data.error) {
                ingestProgressFill.style.width = '100%';
                ingestProgressFill.style.background = 'var(--error)';
                ingestProgressText.textContent = `Error: ${data.error}`;
            } else if (data.result) {
                ingestProgressFill.style.width = '100%';
                ingestProgressText.textContent =
                    `Done! ${data.result.total_ingested.toLocaleString()} documents ingested.`;
            }
            btnStartIngest.disabled = false;
        }
    } catch (err) {
        ingestProgressText.textContent = `Poll error: ${err.message}`;
        setTimeout(pollIngestion, 3000);
    }
}

// ================================================================
// Utilities
// ================================================================

function downloadFile(path, filename) {
    if (!path) return;
    const a = document.createElement('a');
    a.href = path;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
}

function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

function formatTime(isoString) {
    if (!isoString) return '';
    const d = new Date(isoString);
    const now = new Date();
    const diff = now - d;

    if (diff < 60000) return 'just now';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
    return d.toLocaleDateString();
}

function showError(message) {
    if (!globalError) return;
    globalErrorMessage.textContent = message;
    globalError.classList.remove('hidden');
}

function hideError() {
    if (!globalError) return;
    globalError.classList.add('hidden');
}

// ================================================================
// RAG Search
// ================================================================

async function runRagSearch() {
    const query = ragSearchQuery.value.trim();
    if (!query) return;

    btnRunRagSearch.disabled = true;
    btnRunRagSearch.textContent = 'Searching...';
    ragSearchResults.innerHTML = '<p style="color:var(--text-muted);font-size:12px;">Searching database...</p>';

    try {
        const response = await fetch('/api/rag/search', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: query, top_k: 3 }),
        });

        const data = await response.json();
        btnRunRagSearch.disabled = false;
        btnRunRagSearch.textContent = 'Search';

        if (data.error) {
            ragSearchResults.innerHTML = `<p style="color:var(--error);font-size:12px;">Error: ${escapeHtml(data.error)}</p>`;
            return;
        }

        if (!data.results || data.results.length === 0) {
            ragSearchResults.innerHTML = '<p style="color:var(--text-muted);font-size:12px;">No results found.</p>';
            return;
        }

        ragSearchResults.innerHTML = data.results.map((r, i) => `
            <div style="background:var(--bg-deep); border:1px solid var(--border-medium); border-radius:var(--radius-sm); padding:12px;">
                <div style="font-size:11px; color:var(--text-accent); margin-bottom:6px; font-weight:bold;">Result ${i+1} — Form UID: ${escapeHtml(r.uid || 'N/A')}</div>
                <div style="font-size:12px; color:var(--text-primary); margin-bottom:8px;">${escapeHtml(r.description).replace(/\n/g, '<br>')}</div>
                ${r.cadquery_code ? `<pre style="font-size:11px; color:#c9d1d9; background:#000; padding:8px; border-radius:4px; max-height:150px; overflow-y:auto; overflow-x:auto;"><code>${escapeHtml(r.cadquery_code)}</code></pre>` : ''}
            </div>
        `).join('');

    } catch (err) {
        btnRunRagSearch.disabled = false;
        btnRunRagSearch.textContent = 'Search';
        ragSearchResults.innerHTML = `<p style="color:var(--error);font-size:12px;">Network Error: ${escapeHtml(err.message)}</p>`;
    }
}
