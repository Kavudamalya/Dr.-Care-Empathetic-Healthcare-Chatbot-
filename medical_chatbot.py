"""
Emotion-Aware Medical Chatbot (Offline)
Requirements:
- pip install transformers torch sentencepiece langchain-community
- pip install ollama (and install Ollama from https://ollama.ai)
- Run: ollama pull llama3.2:3b (or any other model)
"""

import torch
from transformers import pipeline
import json
from datetime import datetime

class EmotionAwareMedicalChatbot:
    def __init__(self):
        """Initialize the chatbot with emotion detection and Ollama"""
        print("Initializing Emotion-Aware Medical Chatbot...")
        
        # Initialize emotion classifier (offline after first download)
        print("Loading emotion detection model...")
        self.emotion_classifier = pipeline(
            "text-classification",
            model="j-hartmann/emotion-english-distilroberta-base",
            top_k=None,
            device=0 if torch.cuda.is_available() else -1
        )
        
        # Initialize Ollama (make sure Ollama is running)
        try:
            import ollama
            self.ollama_client = ollama
            self.model_name = "llama3.2:1b"  # Fast! Use "llama3.2:3b" for better quality but slower
            print(f"Using Ollama model: {self.model_name}")
            
            # Pre-load model into memory for faster responses
            print("Pre-loading model (first time may take 30 seconds)...")
            try:
                self.ollama_client.chat(
                    model=self.model_name,
                    messages=[{"role": "user", "content": "Hi"}],
                    options={"num_predict": 10}
                )
                print("✓ Model loaded and ready!")
            except Exception as e:
                print(f"Note: Model will load on first query ({str(e)})")
                
        except ImportError:
            print("ERROR: Ollama not installed. Run: pip install ollama")
            print("Also install Ollama from https://ollama.ai")
            exit(1)
        
        # Conversation history
        self.conversation_history = []
        
        # Emotion to response style mapping
        self.emotion_responses = {
            "anger": "I understand this is frustrating for you. Let's work through this together calmly.",
            "fear": "I can sense you're worried. It's completely normal to feel this way. Let me help ease your concerns.",
            "sadness": "I'm here to support you. It's okay to feel this way, and we'll address your concerns together.",
            "joy": "I'm glad you're feeling positive! Let's continue with your health discussion.",
            "surprise": "I understand this might be unexpected. Let me provide you with clear information.",
            "disgust": "I understand your concern. Let's discuss this in a way that's comfortable for you.",
            "neutral": "I'm here to help you with your health questions."
        }
        
        print("✓ Chatbot initialized successfully!\n")
    
    def detect_emotion(self, text):
        """Detect emotion from user's text"""
        results = self.emotion_classifier(text)[0]
        # Get the emotion with highest score
        top_emotion = max(results, key=lambda x: x['score'])
        return top_emotion['label'], top_emotion['score']
    
    def create_medical_prompt(self, user_input, emotion, emotion_score):
        """Create a context-aware prompt for the medical chatbot"""
        
        # Get conversation context (only last 2 exchanges for speed)
        context = "\n".join([
            f"{'User' if msg['role'] == 'user' else 'Assistant'}: {msg['content']}"
            for msg in self.conversation_history[-4:]  # Reduced from 6 to 4
        ])
        
        system_prompt = f"""You are Dr. Care, a medical assistant. User feels {emotion}. Give a brief, empathetic response (2-3 sentences max).

User: {user_input}"""

        return system_prompt
    
    def get_response(self, user_input):
        """Get chatbot response using Ollama"""
        
        # Detect emotion
        emotion, emotion_score = self.detect_emotion(user_input)
        print(f"\n🎭 Detected emotion: {emotion.upper()} (confidence: {emotion_score:.2%})")
        
        # Add emotional acknowledgment
        emotion_ack = self.emotion_responses.get(emotion, self.emotion_responses["neutral"])
        
        # Create prompt
        prompt = self.create_medical_prompt(user_input, emotion, emotion_score)
        
        # Get response from Ollama
        try:
            print(f"\n💭 Thinking... (using {self.model_name})")
            
            # Use streaming for faster perceived response
            stream = self.ollama_client.chat(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": user_input}
                ],
                stream=True,
                options={
                    "temperature": 0.7,
                    "num_predict": 150,  # Even shorter for speed
                    "num_ctx": 1024,     # Smaller context window
                    "top_k": 40,         # Faster sampling
                    "top_p": 0.9,        # Faster sampling
                    "repeat_penalty": 1.1
                }
            )
            
            print(f"\n🤖 Dr. Care: ", end="", flush=True)
            bot_response = ""
            for chunk in stream:
                content = chunk['message']['content']
                print(content, end="", flush=True)
                bot_response += content
            print()  # New line after complete response
            
            # Prepend emotion acknowledgment if emotion is strong
            if emotion_score > 0.6 and emotion != "neutral":
                bot_response = f"{emotion_ack}\n\n{bot_response}"
            
            # Update conversation history
            self.conversation_history.append({
                "role": "user",
                "content": user_input,
                "emotion": emotion,
                "timestamp": datetime.now().isoformat()
            })
            self.conversation_history.append({
                "role": "assistant",
                "content": bot_response,
                "timestamp": datetime.now().isoformat()
            })
            
            return bot_response
            
        except Exception as e:
            return f"Error connecting to Ollama: {str(e)}\nMake sure Ollama is running and you've pulled the model with: ollama pull {self.model_name}"
    
    def save_conversation(self, filename="conversation_history.json"):
        """Save conversation history to file"""
        with open(filename, 'w') as f:
            json.dump(self.conversation_history, f, indent=2)
        print(f"\n💾 Conversation saved to {filename}")
    
    def chat(self):
        """Main chat loop"""
        print("=" * 60)
        print("     EMOTION-AWARE MEDICAL CHATBOT")
        print("=" * 60)
        print("\nHello! I'm Dr. Care, your medical assistant.")
        print("I can help with general health questions and concerns.")
        print("\nCommands:")
        print("  - Type 'quit' or 'exit' to end the conversation")
        print("  - Type 'save' to save conversation history")
        print("=" * 60)
        
        while True:
            try:
                user_input = input("\n😊 You: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() in ['quit', 'exit', 'bye']:
                    print("\n🤖 Dr. Care: Take care! Remember to consult a healthcare professional for any medical concerns. Goodbye!")
                    save_choice = input("\nWould you like to save the conversation? (yes/no): ")
                    if save_choice.lower() in ['yes', 'y']:
                        self.save_conversation()
                    break
                
                if user_input.lower() == 'save':
                    self.save_conversation()
                    continue
                
                # Get and display response
                response = self.get_response(user_input)
                print(f"\n🤖 Dr. Care: {response}")
                
            except KeyboardInterrupt:
                print("\n\nConversation interrupted.")
                break
            except Exception as e:
                print(f"\n❌ Error: {str(e)}")


def main():
    """Main function to run the chatbot"""
    try:
        chatbot = EmotionAwareMedicalChatbot()
        chatbot.chat()
    except Exception as e:
        print(f"Failed to initialize chatbot: {str(e)}")
        print("\nTroubleshooting:")
        print("1. Make sure Ollama is installed: https://ollama.ai")
        print("2. Pull a model: ollama pull llama3.2:3b")
        print("3. Install required packages: pip install transformers torch ollama")


if __name__ == "__main__":
    main()