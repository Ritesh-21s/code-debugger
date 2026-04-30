from groq import Groq
import os
import sys

# Hack to import config when running directly or correctly resolving path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config.settings_manager import config

class AIClient:
    def __init__(self):
        self.model = "llama-3.3-70b-versatile"
        
    def get_client(self):
        # We fetch the api key dynamically in case user updates it in settings
        api_key = config.get("api_key")
        if not api_key:
            return None
        return Groq(api_key=api_key)

    def generate_completion(self, system_prompt, user_prompt, max_tokens=1024, temperature=0.7, model=None):
        client = self.get_client()
        if not client:
            return "Error: AI API Key not configured. Please add it in Settings."
        
        target_model = model if model else self.model
        
        try:
            chat_completion = client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ],
                model=target_model,
                max_tokens=max_tokens,
                temperature=temperature
            )
            return chat_completion.choices[0].message.content
        except Exception as e:
            return f"AI Error: {str(e)}"

    def get_ghost_suggestion(self, code_before_cursor, code_after_cursor, language="python"):
        """
        Fast completion for live-typing. We use a lower temperature.
        """
        system_prompt = (
            f"You are an expert {language} autocomplete AI. "
            "You provide ONLY the code that should come immediately after the cursor. "
            "Do not provide markdown, do not provide explanations."
        )
        # Context window construction
        prompt = f"Code before cursor:\n```\n{code_before_cursor}\n```\nCode after cursor:\n```\n{code_after_cursor}\n```\nContinue the code immediately after the cursor:"
        
        return self.generate_completion(system_prompt, prompt, max_tokens=64, temperature=0.2)
