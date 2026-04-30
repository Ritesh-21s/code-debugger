import json
import re

class AICommandHelper:
    def __init__(self, ai_client):
        self.ai_client = ai_client

    def parse_command(self, user_input):
        """
        Uses AI to convert natural language command into structured JSON.
        Returns a dictionary or None if it fails.
        """
        system_prompt = (
            "You are a command parser for a file management and code editing application. "
            "Convert the user's natural language command into a structured JSON object. "
            "Respond ONLY with valid JSON. Do not include markdown blocks like ```json ... ```. Just the raw JSON.\n\n"
            "Supported actions and expected formats:\n"
            "1.  create_file:   {\"action\": \"create_file\",   \"name\": \"filename.ext\", \"location\": \"path/or/null\", \"type_hint\": \"python/html/etc or null\", \"content\": \"optional content\"}\n"
            "2.  create_folder: {\"action\": \"create_folder\", \"name\": \"foldername\",   \"location\": \"path/or/null\"}\n"
            "3.  delete_file:   {\"action\": \"delete_file\",   \"name\": \"filename.ext\", \"location\": \"path/or/null\"}\n"
            "4.  delete_folder: {\"action\": \"delete_folder\", \"name\": \"foldername\",   \"location\": \"path/or/null\"}\n"
            "5.  rename_file:   {\"action\": \"rename_file\",   \"old_name\": \"old.ext\",  \"new_name\": \"new.ext\", \"location\": \"path/or/null\"}\n"
            "6.  rename_folder: {\"action\": \"rename_folder\", \"old_name\": \"old\",      \"new_name\": \"new\",     \"location\": \"path/or/null\"}\n"
            "7.  move_file:     {\"action\": \"move_file\",     \"name\": \"filename.ext\", \"source\": \"path/or/null\",      \"destination\": \"path\"}\n"
            "8.  copy_file:     {\"action\": \"copy_file\",     \"name\": \"filename.ext\", \"source\": \"path/or/null\",      \"destination\": \"path\"}\n"
            "9.  open_file:     {\"action\": \"open_file\",     \"name\": \"filename.ext\", \"location\": \"path/or/null\"}\n"
            "10. open_folder:   {\"action\": \"open_folder\",   \"name\": \"foldername\",   \"location\": \"path/or/null\"}\n"
            "11. save_file:     {\"action\": \"save_file\",     \"name\": \"filename.ext or null\", \"location\": \"path/or/null\"}\n"
            "12. overwrite_file:{\"action\": \"overwrite_file\",\"name\": \"filename.ext\", \"location\": \"path/or/null\"}\n"
            "13. append_file:   {\"action\": \"append_file\",   \"name\": \"filename.ext\", \"location\": \"path/or/null\", \"content\": \"text to append\"}\n"
            "14. edit_code:     {\"action\": \"edit_code\", \"prompt\": \"the full user request about changing code\", \"target_file\": \"filename.ext or null\"}\n\n"
            "IMPORTANT: Use 'edit_code' when the user wants to CHANGE, MODIFY, FIX, ADD, or UPDATE the actual code/content "
            "inside a file — for example: 'change the background color', 'add a dark mode', 'fix the login function', "
            "'add error handling to utils.py', 'make the button red in calculator.html'. "
            "Use 'edit_code' even if the user mentions a specific filename — the key signal is that they want code to be EDITED.\n"
            "Use the other actions only for file/folder MANAGEMENT (creating, deleting, renaming, moving, opening, saving).\n\n"
            "If you don't understand the command at all, return {\"action\": \"unknown\"}. "
            "If location/target_file is not specified or not applicable, use null."
        )

        try:
            # We use a relatively low temperature for deterministic parsing
            response = self.ai_client.generate_completion(system_prompt, user_input, max_tokens=256, temperature=0.1)
            
            # Clean up potential markdown formatting just in case
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            response = response.strip()

            parsed = json.loads(response)
            return parsed
        except Exception as e:
            print(f"AI Parsing Error: {e}")
            return None
