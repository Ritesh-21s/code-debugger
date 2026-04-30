import json

class CodeFixer:
    """
    Advanced code fixer designed to be powered by qwen/qwen3-32b.
    """
    def __init__(self, ai_client):
        self.ai_client = ai_client
        self.model_override = "qwen/qwen3-32b"

    def analyze_and_fix(self, file_content, filename, error_message=None):
        """
        Analyzes the file content for errors (syntax/runtime/logical),
        and returns the fully repaired code and an explanation.
        """
        system_prompt = (
            "You are an expert, highly advanced code repair engine. "
            "Your task is to analyze the provided code, detect syntax, runtime, or logical errors, "
            "and fix them entirely. "
            "You must respond ONLY with a valid JSON object in this exact format:\n"
            "{\n"
            "  \"success\": true,\n"
            "  \"summary\": \"<brief explanation of what you fixed and why>\",\n"
            "  \"changes\": [\n"
            "    {\n"
            "      \"file\": \"<filename>\",\n"
            "      \"action\": \"replace\",\n"
            "      \"content\": \"<the complete repaired code>\"\n"
            "    }\n"
            "  ]\n"
            "}\n"
            "RULES:\n"
            "1. Output the FULL repaired code, not just diffs.\n"
            "2. Do NOT output reasoning, explanations, markdown fences (```json), or <think> tags. Only RAW JSON."
        )

        user_prompt = f"Filename: {filename}\n\nCode:\n```\n{file_content}\n```\n"
        if error_message:
            user_prompt += f"\nReported Error/Context:\n{error_message}\n"
            
        user_prompt += "\nPlease fix the code and provide the JSON response."

        response = self.ai_client.generate_completion(
            system_prompt, 
            user_prompt, 
            max_tokens=4000, 
            temperature=0.2, 
            model=self.model_override
        )
        
        from utils.json_parser import extract_json
        result = extract_json(response)

        if not result:
            print(f"Failed to parse CodeFixer JSON. Response: {response[:200]}")
            return file_content, "Failed to parse AI output. No fixes applied."
            
        success = result.get("success", False)
        summary = result.get("summary", "No changes made.")
        changes = result.get("changes", [])

        if success and changes:
            return changes[0].get("content", file_content), summary
        else:
            return file_content, summary
