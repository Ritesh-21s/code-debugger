import json

class QAAssistant:
    def __init__(self, ai_client):
        self.ai_client = ai_client
        self.history = [] # List of {"role": "...", "content": "..."}

    def ask(self, query, workspace_context):
        system_prompt = (
            "You are an expert AI developer assistant embedded within an IDE's Q/A Assistant Tab. "
            "Your job is to answer user questions, explain concepts, and suggest terminal commands based on the workspace context. "
            "You have memory of previous messages. "
            "If the user asks to run, install, deploy, create, or fix something, suggest the appropriate terminal command. "
            "Dangerous commands (like 'rm -rf', format, delete all) must be flagged with is_dangerous=true. "
            "Respond in pure JSON format (NO markdown wrappers, NO extra text) with the following structure:\n"
            "{\n"
            '  "response": "Your conversational response/explanation",\n'
            '  "command": "The suggested terminal command (if any, otherwise empty string)",\n'
            '  "is_dangerous": false\n'
            "}"
        )

        # Build context prompt
        context_str = f"--- Workspace Context ---\n{workspace_context}\n-----------------------\n"
        
        # Add history to prompt to simulate memory (AIClient currently just takes system and user prompt, 
        # so we will bundle history into the user prompt)
        history_str = ""
        if self.history:
            history_str = "--- Previous Conversation ---\n"
            for msg in self.history[-6:]: # Keep last 6 messages
                history_str += f"{msg['role'].capitalize()}: {msg['content']}\n"
            history_str += "-----------------------------\n"

        full_user_prompt = f"{context_str}\n{history_str}\nUser: {query}\nProvide your JSON response:"

        # Call AI
        response_text = self.ai_client.generate_completion(
            system_prompt=system_prompt,
            user_prompt=full_user_prompt,
            max_tokens=512,
            temperature=0.3
        )
        
        # Save user query to history
        self.history.append({"role": "user", "content": query})

        # Parse JSON
        try:
            clean_resp = response_text.strip()
            if clean_resp.startswith("```json"):
                clean_resp = clean_resp[7:]
            if clean_resp.startswith("```"):
                clean_resp = clean_resp[3:]
            if clean_resp.endswith("```"):
                clean_resp = clean_resp[:-3]
                
            data = json.loads(clean_resp.strip())
            
            # Save assistant response to history
            self.history.append({"role": "assistant", "content": data.get("response", "")})
            
            return data
        except Exception:
            # Fallback
            fallback_resp = "I encountered an error parsing my own output. Raw text:\n" + response_text
            self.history.append({"role": "assistant", "content": fallback_resp})
            return {
                "response": fallback_resp,
                "command": "",
                "is_dangerous": False
            }

    def clear_memory(self):
        self.history = []
