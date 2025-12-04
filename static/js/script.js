// Medical Chatbot Frontend Logic

let currentChatId = null;
let isTyping = false;

// DOM Elements
const messagesContainer = document.getElementById('messagesContainer');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const newChatBtn = document.getElementById('newChatBtn');
const deleteChatBtn = document.getElementById('deleteChatBtn');
const chatList = document.getElementById('chatList');
const loadingOverlay = document.getElementById('loadingOverlay');
const charCount = document.getElementById('charCount');
const menuToggle = document.getElementById('menuToggle');
const sidebar = document.getElementById('sidebar');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadChatList();
    createNewChat();
    setupEventListeners();
});

// Setup Event Listeners
function setupEventListeners() {
    sendBtn.addEventListener('click', sendMessage);
    messageInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    
    messageInput.addEventListener('input', () => {
        autoResizeTextarea();
        updateCharCount();
    });
    
    newChatBtn.addEventListener('click', createNewChat);
    deleteChatBtn.addEventListener('click', deleteCurrentChat);
    menuToggle.addEventListener('click', toggleSidebar);
}

// Toggle Sidebar (Mobile)
function toggleSidebar() {
    sidebar.classList.toggle('active');
}

// Auto-resize textarea
function autoResizeTextarea() {
    messageInput.style.height = 'auto';
    messageInput.style.height = Math.min(messageInput.scrollHeight, 120) + 'px';
}

// Update character count
function updateCharCount() {
    const count = messageInput.value.length;
    charCount.textContent = `${count} / 500`;
    
    if (count > 500) {
        charCount.style.color = 'var(--danger-color)';
        messageInput.value = messageInput.value.substring(0, 500);
    } else {
        charCount.style.color = 'var(--text-muted)';
    }
}

// Show/Hide Loading
function showLoading(show = true) {
    if (show) {
        loadingOverlay.classList.add('active');
    } else {
        loadingOverlay.classList.remove('active');
    }
}

// Load Chat List
async function loadChatList() {
    try {
        const response = await fetch('/api/chat/list');
        const data = await response.json();
        
        if (data.success) {
            renderChatList(data.chats);
        }
    } catch (error) {
        console.error('Error loading chat list:', error);
    }
}

// Render Chat List
function renderChatList(chats) {
    chatList.innerHTML = '';
    
    if (chats.length === 0) {
        chatList.innerHTML = '<div style="padding: 20px; text-align: center; color: var(--text-muted);">No saved chats yet</div>';
        return;
    }
    
    chats.forEach(chat => {
        const chatItem = document.createElement('div');
        chatItem.className = 'chat-item';
        if (chat.id === currentChatId) {
            chatItem.classList.add('active');
        }
        
        const date = new Date(chat.updated_at);
        const timeAgo = getTimeAgo(date);
        
        chatItem.innerHTML = `
            <div class="chat-item-title">${chat.title}</div>
            <div class="chat-item-meta">
                <span><i class="fas fa-message"></i> ${chat.message_count} messages</span>
                <span>${timeAgo}</span>
            </div>
        `;
        
        chatItem.addEventListener('click', () => loadChat(chat.id));
        chatList.appendChild(chatItem);
    });
}

// Get time ago string
function getTimeAgo(date) {
    const seconds = Math.floor((new Date() - date) / 1000);
    
    if (seconds < 60) return 'Just now';
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
    if (seconds < 604800) return `${Math.floor(seconds / 86400)}d ago`;
    return date.toLocaleDateString();
}

// Create New Chat
async function createNewChat() {
    try {
        showLoading(true);
        
        const response = await fetch('/api/chat/new', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            currentChatId = data.chat_id;
            clearMessages();
            showWelcomeMessage();
            await loadChatList();
            
            // Show greeting message
            setTimeout(() => {
                addBotMessage("Hello! I'm Dr. Care, your medical assistant. I'm here to help you with health questions and concerns. How are you feeling today?");
            }, 500);
        }
    } catch (error) {
        console.error('Error creating new chat:', error);
        alert('Failed to create new chat. Please try again.');
    } finally {
        showLoading(false);
    }
}

// Load Chat
async function loadChat(chatId) {
    try {
        showLoading(true);
        
        const response = await fetch(`/api/chat/${chatId}`);
        const data = await response.json();
        
        if (data.success) {
            currentChatId = chatId;
            clearMessages();
            renderMessages(data.chat.messages);
            await loadChatList();
            
            // Close sidebar on mobile
            sidebar.classList.remove('active');
        }
    } catch (error) {
        console.error('Error loading chat:', error);
        alert('Failed to load chat. Please try again.');
    } finally {
        showLoading(false);
    }
}

// Delete Current Chat
async function deleteCurrentChat() {
    if (!currentChatId) {
        alert('No chat to delete');
        return;
    }
    
    if (!confirm('Are you sure you want to delete this chat? This action cannot be undone.')) {
        return;
    }
    
    try {
        showLoading(true);
        
        const response = await fetch(`/api/chat/${currentChatId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.success) {
            await createNewChat();
        } else {
            alert('Failed to delete chat');
        }
    } catch (error) {
        console.error('Error deleting chat:', error);
        alert('Failed to delete chat. Please try again.');
    } finally {
        showLoading(false);
    }
}

// Clear Messages
function clearMessages() {
    messagesContainer.innerHTML = '';
}

// Show Welcome Message
function showWelcomeMessage() {
    messagesContainer.innerHTML = `
        <div class="welcome-message">
            <div class="bot-avatar-large">
                <i class="fas fa-user-md"></i>
            </div>
            <h1>Welcome to Dr. Care</h1>
            <p>Your emotion-aware medical assistant</p>
            <div class="features">
                <div class="feature">
                    <i class="fas fa-heart"></i>
                    <span>Empathetic responses</span>
                </div>
                <div class="feature">
                    <i class="fas fa-lock"></i>
                    <span>100% Private & Offline</span>
                </div>
                <div class="feature">
                    <i class="fas fa-brain"></i>
                    <span>Emotion detection</span>
                </div>
            </div>
        </div>
    `;
}

// Render Messages
function renderMessages(messages) {
    if (messages.length === 0) {
        showWelcomeMessage();
        return;
    }
    
    messages.forEach(msg => {
        if (msg.role === 'user') {
            addUserMessage(msg.content, msg.emotion, msg.emotion_score, false);
        } else if (msg.role === 'assistant') {
            addBotMessage(msg.content, false);
        }
    });
    
    scrollToBottom();
}

// Add User Message
function addUserMessage(text, emotion = null, emotionScore = null, scroll = true) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message user';
    
    const emotionBadge = emotion ? `
        <span class="emotion-badge">
            <i class="fas fa-${getEmotionIcon(emotion)}"></i>
            ${emotion} ${emotionScore ? `(${(emotionScore * 100).toFixed(0)}%)` : ''}
        </span>
    ` : '';
    
    messageDiv.innerHTML = `
        <div class="message-avatar">
            <i class="fas fa-user"></i>
        </div>
        <div class="message-content">
            <div class="message-text">${escapeHtml(text)}</div>
            <div class="message-meta">
                ${emotionBadge}
                <span>${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
            </div>
        </div>
    `;
    
    messagesContainer.appendChild(messageDiv);
    if (scroll) scrollToBottom();
}

// Add Bot Message
function addBotMessage(text, scroll = true) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message bot';
    
    messageDiv.innerHTML = `
        <div class="message-avatar">
            <i class="fas fa-user-md"></i>
        </div>
        <div class="message-content">
            <div class="message-text">${escapeHtml(text)}</div>
            <div class="message-meta">
                <span>${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
            </div>
        </div>
    `;
    
    messagesContainer.appendChild(messageDiv);
    if (scroll) scrollToBottom();
}

// Add Typing Indicator
function addTypingIndicator() {
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message bot';
    typingDiv.id = 'typingIndicator';
    
    typingDiv.innerHTML = `
        <div class="message-avatar">
            <i class="fas fa-user-md"></i>
        </div>
        <div class="message-content">
            <div class="typing-indicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>
    `;
    
    messagesContainer.appendChild(typingDiv);
    scrollToBottom();
}

// Remove Typing Indicator
function removeTypingIndicator() {
    const typingIndicator = document.getElementById('typingIndicator');
    if (typingIndicator) {
        typingIndicator.remove();
    }
}

// Send Message
async function sendMessage() {
    const text = messageInput.value.trim();
    
    if (!text || isTyping) return;
    
    if (!currentChatId) {
        alert('Please create a new chat first');
        return;
    }
    
    // Add user message
    addUserMessage(text);
    
    // Clear input
    messageInput.value = '';
    messageInput.style.height = 'auto';
    updateCharCount();
    
    // Disable input
    isTyping = true;
    messageInput.disabled = true;
    sendBtn.disabled = true;
    
    // Show typing indicator
    addTypingIndicator();
    
    try {
        const response = await fetch('/api/message', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: text,
                chat_id: currentChatId
            })
        });
        
        const data = await response.json();
        
        removeTypingIndicator();
        
        if (data.success) {
            // Update user message with emotion
            const messages = messagesContainer.querySelectorAll('.message.user');
            const lastUserMessage = messages[messages.length - 1];
            if (lastUserMessage) {
                const emotionBadge = `
                    <span class="emotion-badge">
                        <i class="fas fa-${getEmotionIcon(data.emotion)}"></i>
                        ${data.emotion} (${(data.emotion_score * 100).toFixed(0)}%)
                    </span>
                `;
                const metaDiv = lastUserMessage.querySelector('.message-meta');
                metaDiv.insertAdjacentHTML('afterbegin', emotionBadge);
            }
            
            // Add bot response
            addBotMessage(data.bot_message.content);
            
            // Reload chat list to update
            await loadChatList();
        } else {
            addBotMessage('Sorry, I encountered an error. Please try again.');
        }
    } catch (error) {
        console.error('Error sending message:', error);
        removeTypingIndicator();
        addBotMessage('Sorry, I could not connect to the server. Please make sure the chatbot is running.');
    } finally {
        isTyping = false;
        messageInput.disabled = false;
        sendBtn.disabled = false;
        messageInput.focus();
    }
}

// Get Emotion Icon
function getEmotionIcon(emotion) {
    const icons = {
        'joy': 'smile',
        'sadness': 'sad-tear',
        'anger': 'angry',
        'fear': 'grimace',
        'surprise': 'surprise',
        'disgust': 'frown',
        'neutral': 'meh'
    };
    return icons[emotion] || 'meh';
}

// Scroll to Bottom
function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}