

from flask import Flask, render_template, request, jsonify, session
from medical_chatbot import EmotionAwareMedicalChatbot
import json
import os
from datetime import datetime
import uuid

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-in-production'  # Change this in production

# Directory to store chat sessions
CHATS_DIR = 'chat_sessions'
if not os.path.exists(CHATS_DIR):
    os.makedirs(CHATS_DIR)

# Store active chatbot instances (one per session)
chatbot_instances = {}


def get_chatbot():
    """Get or create chatbot instance for current session"""
    session_id = session.get('session_id')
    if not session_id:
        session_id = str(uuid.uuid4())
        session['session_id'] = session_id
    
    if session_id not in chatbot_instances:
        chatbot_instances[session_id] = EmotionAwareMedicalChatbot()
    
    return chatbot_instances[session_id]

def get_chat_file_path(chat_id):
    """Get file path for a chat session"""
    return os.path.join(CHATS_DIR, f"chat_{chat_id}.json")


def load_chat(chat_id):
    """Load a chat session from file"""
    file_path = get_chat_file_path(chat_id)
    if os.path.exists(file_path):
        with open(file_path, 'r') as f:
            return json.load(f)
    return None


def save_chat(chat_id, chat_data):
    """Save a chat session to file"""
    file_path = get_chat_file_path(chat_id)
    with open(file_path, 'w') as f:
        json.dump(chat_data, f, indent=2)


def list_all_chats():
    """List all saved chat sessions"""
    chats = []
    if os.path.exists(CHATS_DIR):
        for filename in os.listdir(CHATS_DIR):
            if filename.startswith('chat_') and filename.endswith('.json'):
                chat_id = filename.replace('chat_', '').replace('.json', '')
                chat_data = load_chat(chat_id)
                if chat_data:
                    chats.append({
                        'id': chat_id,
                        'title': chat_data.get('title', 'Untitled Chat'),
                        'created_at': chat_data.get('created_at'),
                        'updated_at': chat_data.get('updated_at'),
                        'message_count': len(chat_data.get('messages', []))
                    })
    
    # Sort by updated_at (most recent first)
    chats.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
    return chats


@app.route('/')
def index():
    """Render the main chat interface"""
    return render_template('index.html')


@app.route('/api/chat/new', methods=['POST'])
def new_chat():
    """Create a new chat session"""
    chat_id = str(uuid.uuid4())
    chat_data = {
        'id': chat_id,
        'title': 'New Chat',
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat(),
        'messages': []
    }
    save_chat(chat_id, chat_data)
    
    # Reset chatbot instance
    chatbot = get_chatbot()
    chatbot.conversation_history = []
    
    return jsonify({
        'success': True,
        'chat_id': chat_id,
        'chat': chat_data
    })


@app.route('/api/chat/list', methods=['GET'])
def list_chats():
    """Get list of all chat sessions"""
    chats = list_all_chats()
    return jsonify({
        'success': True,
        'chats': chats
    })


@app.route('/api/chat/<chat_id>', methods=['GET'])
def get_chat(chat_id):
    """Get a specific chat session"""
    chat_data = load_chat(chat_id)
    if chat_data:
        # Load conversation history into chatbot
        chatbot = get_chatbot()
        chatbot.conversation_history = []
        
        for msg in chat_data.get('messages', []):
            if msg['role'] in ['user', 'assistant']:
                chatbot.conversation_history.append({
                    'role': msg['role'],
                    'content': msg['content'],
                    'emotion': msg.get('emotion'),
                    'timestamp': msg.get('timestamp')
                })
        
        return jsonify({
            'success': True,
            'chat': chat_data
        })
    
    return jsonify({
        'success': False,
        'error': 'Chat not found'
    }), 404


@app.route('/api/chat/<chat_id>', methods=['DELETE'])
def delete_chat(chat_id):
    """Delete a chat session"""
    file_path = get_chat_file_path(chat_id)
    if os.path.exists(file_path):
        os.remove(file_path)
        return jsonify({
            'success': True,
            'message': 'Chat deleted successfully'
        })
    
    return jsonify({
        'success': False,
        'error': 'Chat not found'
    }), 404


@app.route('/api/message', methods=['POST'])
def send_message():
    """Send a message and get chatbot response"""
    data = request.json
    user_message = data.get('message', '').strip()
    chat_id = data.get('chat_id')
    
    if not user_message:
        return jsonify({
            'success': False,
            'error': 'Message cannot be empty'
        }), 400
    
    if not chat_id:
        return jsonify({
            'success': False,
            'error': 'Chat ID is required'
        }), 400
    
    try:
        # Get chatbot instance
        chatbot = get_chatbot()
        
        # Detect emotion
        emotion, emotion_score = chatbot.detect_emotion(user_message)
        
        # Get response
        bot_response = chatbot.get_response(user_message)
        
        # Load chat data
        chat_data = load_chat(chat_id)
        if not chat_data:
            return jsonify({
                'success': False,
                'error': 'Chat not found'
            }), 404
        
        # Update title based on first message
        if len(chat_data.get('messages', [])) == 0:
            # Use first few words as title
            title_words = user_message.split()[:5]
            chat_data['title'] = ' '.join(title_words) + ('...' if len(title_words) == 5 else '')
        
        # Add messages to chat
        user_msg = {
            'role': 'user',
            'content': user_message,
            'emotion': emotion,
            'emotion_score': emotion_score,
            'timestamp': datetime.now().isoformat()
        }
        
        bot_msg = {
            'role': 'assistant',
            'content': bot_response,
            'timestamp': datetime.now().isoformat()
        }
        
        if 'messages' not in chat_data:
            chat_data['messages'] = []
        
        chat_data['messages'].append(user_msg)
        chat_data['messages'].append(bot_msg)
        chat_data['updated_at'] = datetime.now().isoformat()
        
        # Save chat
        save_chat(chat_id, chat_data)
        
        return jsonify({
            'success': True,
            'user_message': user_msg,
            'bot_message': bot_msg,
            'emotion': emotion,
            'emotion_score': emotion_score
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'success': True,
        'status': 'healthy',
        'message': 'Chatbot server is running'
    })


if __name__ == '__main__':
    print("\n" + "="*60)
    print("🏥 EMOTION-AWARE MEDICAL CHATBOT WEB APP")
    print("="*60)
    print("\n✅ Server starting...")
    print("📱 Open your browser and go to: http://localhost:5000")
    print("\n⚠️  Make sure Ollama is running!")
    print("💡 Press Ctrl+C to stop the server\n")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)