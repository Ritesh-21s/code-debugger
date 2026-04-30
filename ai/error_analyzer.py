import json

class ErrorAnalyzer:
    def __init__(self, ai_client):
        self.ai_client = ai_client

    def analyze(self, error_output, workspace_context):
        system_prompt = (
            "You are an expert AI developer assistant fixing terminal errors. "
            "Analyze the following error output and workspace context. "
            "Identify the root cause of the error. "
            "Respond in pure JSON format (NO markdown wrappers, NO extra text) with the following structure:\n"
            "{\n"
            '  "explanation": "Brief, simple explanation of what went wrong",\n'
            '  "command": "The suggested terminal command to fix the issue (if any, otherwise empty string)"\n'
            "}"
        )
        
        prompt = (
            f"Workspace Context:\n{workspace_context}\n\n"
            f"Terminal Error Output:\n{error_output}\n\n"
            "Analyze the error and provide the JSON response."
        )

        response = self.ai_client.generate_completion(
            system_prompt=system_prompt,
            user_prompt=prompt,
            max_tokens=256,
            temperature=0.2
        )
        
        try:
            # Strip markdown if AI accidentally adds it
            clean_resp = response.strip()
            if clean_resp.startswith("```json"):
                clean_resp = clean_resp[7:]
            if clean_resp.startswith("```"):
                clean_resp = clean_resp[3:]
            if clean_resp.endswith("```"):
                clean_resp = clean_resp[:-3]
                
            return json.loads(clean_resp.strip())
        except Exception:
            # Fallback if json parsing fails
            return {
                "explanation": f"Failed to parse AI response. Raw output:\n{response}",
                "command": ""
            }
