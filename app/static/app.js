// Session ID generator
const sessionId = Math.random().toString(36).substring(2, 15);

// DOM Elements
const dropzone = document.getElementById('dropzone');
const fileInput = document.getElementById('fileInput');
const uploadStatus = document.getElementById('uploadStatus');
const documentList = document.getElementById('documentList');
const resetBtn = document.getElementById('resetBtn');
const chatForm = document.getElementById('chatForm');
const chatInput = document.getElementById('chatInput');
const chatWindow = document.getElementById('chatWindow');
const sendBtn = document.getElementById('sendBtn');
const chatSubHeader = document.getElementById('chatSubHeader');
const modeSelect = document.getElementById('modeSelect');
const difficultySelect = document.getElementById('difficultySelect');
const quizToggle = document.getElementById('quizToggle');
const modeHint = document.getElementById('modeHint');

// Mode hint messages
const modeHints = {
    standard: '💬 Ask anything from your uploaded documents.',
    study: '🎓 Enter a topic — I will teach it step‑by‑step and quiz you!',
    flashcard: '🃏 Try: "make flashcards for [topic]"',
    mindmap: '🗺️ Try: "mind map of [topic]"',
    compare: '⚖️ Try: "compare [topic A] and [topic B]"'
};
modeSelect.addEventListener('change', () => {
    modeHint.textContent = modeHints[modeSelect.value] || modeHints.standard;
    // Show quiz toggle only in study mode
    document.querySelector('.quiz-toggle').style.display =
        modeSelect.value === 'study' ? 'flex' : 'none';
});
// Init hint and quiz toggle visibility
modeHint.textContent = modeHints[modeSelect.value];
document.querySelector('.quiz-toggle').style.display = 'none';

// Initialize list of documents
updateDocumentList();

// Textarea auto-resize & key actions
chatInput.addEventListener('input', () => {
    chatInput.style.height = 'auto';
    chatInput.style.height = (chatInput.scrollHeight - 4) + 'px';
    sendBtn.disabled = !chatInput.value.trim();
});

chatInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        if (chatInput.value.trim()) {
            chatForm.dispatchEvent(new Event('submit'));
        }
    }
});

// Dropzone Drag & Drop
dropzone.addEventListener('click', () => fileInput.click());

dropzone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropzone.classList.add('dragover');
});

dropzone.addEventListener('dragleave', () => {
    dropzone.classList.remove('dragover');
});

dropzone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropzone.classList.remove('dragover');
    if (e.dataTransfer.files.length > 0) {
        handleUpload(e.dataTransfer.files);
    }
});

fileInput.addEventListener('change', () => {
    if (fileInput.files.length > 0) {
        handleUpload(fileInput.files);
    }
});

// Reset Database click
resetBtn.addEventListener('click', async () => {
    if (!confirm('Are you sure you want to clear the entire vector database and chat history?')) {
        return;
    }
    
    resetBtn.disabled = true;
    resetBtn.innerHTML = '<i class="fa-solid fa-spinner spinner"></i> Resetting...';
    
    try {
        const formData = new FormData();
        formData.append('session_id', sessionId);
        
        const response = await fetch('/api/reset', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        alert(data.message || 'Database reset successfully');
        
        // Clear UI components
        chatWindow.innerHTML = `
            <div class="message bot-message welcome-msg">
                <div class="msg-avatar"><i class="fa-solid fa-robot"></i></div>
                <div class="msg-content">
                    <h3>Database Cleared!</h3>
                    <p>The vector database is now completely empty. Upload new PDFs on the left to start chatting again.</p>
                </div>
            </div>
        `;
        
        updateDocumentList();
    } catch (error) {
        console.error('Reset error:', error);
        alert('Failed to reset database: ' + error.message);
    } finally {
        resetBtn.disabled = false;
        resetBtn.innerHTML = '<i class="fa-solid fa-trash-can"></i> Reset Database';
    }
});

// Chat Submit Form
chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const messageText = chatInput.value.trim();
    if (!messageText) return;

    // Reset input fields
    chatInput.value = '';
    chatInput.style.height = 'auto';
    sendBtn.disabled = true;

    // Append User Bubble
    appendMessage('user', messageText);
    
    // Create and append Bot Loading Bubble
    const botMsgId = appendMessage('bot', '<i class="fa-solid fa-spinner spinner"></i> Thinking...');
    const botContentEl = document.querySelector(`#${botMsgId} .msg-content`);

    try {
        const formData = new FormData();
        formData.append('message', messageText);
        formData.append('session_id', sessionId);
        formData.append('mode', modeSelect.value);
        formData.append('difficulty', difficultySelect.value);
        formData.append('quiz', quizToggle.checked ? 'true' : 'false');

        const response = await fetch('/api/chat', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error(`Server returned code ${response.status}`);
        }

        // Setup streaming reader
        const reader = response.body.getReader();
        const decoder = new TextDecoder('utf-8');
        let fullResponse = '';
        botContentEl.innerHTML = ''; // Clear spinner

        let buffer = '';
        while (true) {
            const { value, done } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            
            // Retain last incomplete line in buffer
            buffer = lines.pop();

            for (const line of lines) {
                const cleanLine = line.trim();
                if (!cleanLine) continue;

                if (cleanLine.startsWith('data: ')) {
                    const rawData = cleanLine.substring(6);
                    if (rawData === '[DONE]') {
                        break;
                    }
                    try {
                        const parsed = JSON.parse(rawData);
                        if (parsed.content) {
                            fullResponse += parsed.content;
                            // Parse markdown using marked.js library
                            botContentEl.innerHTML = marked.parse(fullResponse);
                            chatWindow.scrollTop = chatWindow.scrollHeight;
                        }
                    } catch (err) {
                        console.error('Failed to parse SSE JSON:', err);
                    }
                }
            }
        }
        
        // Render one final time to ensure absolute sync
        botContentEl.innerHTML = marked.parse(fullResponse || "No response received.");
        
    } catch (err) {
        console.error('Chat stream error:', err);
        botContentEl.innerHTML = `<p style="color: var(--danger);"><i class="fa-solid fa-triangle-exclamation"></i> Error: ${err.message}</p>`;
    } finally {
        sendBtn.disabled = !chatInput.value.trim();
    }
});

// File Upload Handler
async function handleUpload(files) {
    uploadStatus.className = 'upload-status loading';
    uploadStatus.innerHTML = '<i class="fa-solid fa-spinner spinner"></i> Reading and indexing PDF chunks...';
    
    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
    }
    
    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            uploadStatus.className = 'upload-status success';
            uploadStatus.innerHTML = `<i class="fa-solid fa-circle-check"></i> ${data.message}`;
            updateDocumentList();
        } else {
            throw new Error(data.detail || 'Internal upload error');
        }
    } catch (error) {
        uploadStatus.className = 'upload-status error';
        uploadStatus.innerHTML = `<i class="fa-solid fa-circle-exclamation"></i> Upload failed: ${error.message}`;
        console.error('Upload error:', error);
    }
}

// Fetch and render list of documents
async function updateDocumentList() {
    try {
        const response = await fetch('/api/documents');
        const data = await response.json();
        
        if (data.documents && data.documents.length > 0) {
            documentList.innerHTML = '';
            data.documents.forEach(docName => {
                const docEl = document.createElement('div');
                docEl.className = 'doc-item';
                docEl.innerHTML = `
                    <div class="doc-info">
                        <i class="fa-solid fa-file-pdf"></i>
                        <span class="doc-name" title="${docName}">${docName}</span>
                    </div>
                    <span class="doc-badge">Indexed</span>
                `;
                documentList.appendChild(docEl);
            });
            chatSubHeader.textContent = `Analyzing ${data.documents.length} document(s) in active index`;
        } else {
            documentList.innerHTML = `
                <div class="empty-docs-state">
                    <i class="fa-solid fa-box-open"></i>
                    <p>No documents uploaded yet</p>
                </div>
            `;
            chatSubHeader.textContent = 'Ready to analyze uploaded documents';
        }
    } catch (error) {
        console.error('Failed to load document list:', error);
    }
}

// Helper to append messaging cards
function appendMessage(role, text) {
    const msgId = 'msg-' + Date.now();
    const msgEl = document.createElement('div');
    msgEl.className = `message ${role}-message`;
    msgEl.id = msgId;

    const avatarHtml = role === 'bot' 
        ? '<div class="msg-avatar"><i class="fa-solid fa-robot"></i></div>'
        : '<div class="msg-avatar"><i class="fa-solid fa-user"></i></div>';

    // User message text is safe to render raw text, bot can contain markdown HTML
    const contentHtml = role === 'user'
        ? `<div class="msg-content"><p>${escapeHtml(text)}</p></div>`
        : `<div class="msg-content">${text}</div>`;

    msgEl.innerHTML = avatarHtml + contentHtml;
    chatWindow.appendChild(msgEl);
    chatWindow.scrollTop = chatWindow.scrollHeight;
    
    return msgId;
}

// Action suggestions clicks
function applySuggestion(suggestionText) {
    chatInput.value = suggestionText;
    chatInput.style.height = 'auto';
    chatInput.style.height = (chatInput.scrollHeight - 4) + 'px';
    sendBtn.disabled = false;
    chatInput.focus();
}

// Simple HTML escaping helper
function escapeHtml(unsafe) {
    return unsafe
         .replace(/&/g, "&amp;")
         .replace(/</g, "&lt;")
         .replace(/>/g, "&gt;")
         .replace(/"/g, "&quot;")
         .replace(/'/g, "&#039;");
}
