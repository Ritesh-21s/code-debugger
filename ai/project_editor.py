import json
import os
import sys

# Hack to import from other modules
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from ai.ai_client import AIClient
from files.file_manager import FileManager
from utils.formatter_engine import format_code

class ProjectEditor:
    def __init__(self, ai_client: AIClient, file_manager: FileManager):
        self.ai_client = ai_client
        self.file_manager = file_manager

    def edit_project(self, prompt, project_folder, progress_callback=None, model_override=None):
        """
        Modifies an existing project based on a prompt.
        """
        if not os.path.exists(project_folder):
            raise Exception("Selected project folder does not exist.")
            
        if progress_callback:
            progress_callback("Reading existing project files...")

        # 1. Read existing project files
        project_context = self._gather_project_files(project_folder)
        if not project_context:
            raise Exception("No readable text files found in the project folder.")

        # 2. Formulate prompt
        system_prompt = (
            "You are an expert software developer assisting in editing an existing project. "
            "You are given the contents of the current files in the project and a user's request for changes. "
            "You MUST respond ONLY with a valid JSON object in this exact format:\n"
            "{\n"
            "  \"success\": true,\n"
            "  \"summary\": \"Short description of what changed\",\n"
            "  \"changes\": [\n"
            "    {\n"
            "      \"file\": \"relative/path/to/script.js\",\n"
            "      \"action\": \"replace\",\n"
            "      \"content\": \"// Complete updated content of the file...\"\n"
            "    }\n"
            "  ]\n"
            "}\n\n"
            "RULES:\n"
            "1. Output the FULL content of the file being modified, not just snippets or diffs.\n"
            "2. Do NOT output reasoning, explanations, markdown fences (```json), or <think> tags.\n"
            "3. If no files need updating, return success: true with an empty changes array.\n"
            "4. Only output RAW JSON."
        )

        user_prompt = f"User Request: {prompt}\n\nCurrent Project Files:\n"
        for file_info in project_context:
            user_prompt += f"\n--- {file_info['filename']} ---\n{file_info['content']}\n"

        if progress_callback:
            progress_callback("AI is analyzing and generating updates...")

        response_text = self.ai_client.generate_completion(system_prompt, user_prompt, max_tokens=4000, temperature=0.5, model=model_override)

        # Robust extraction
        from utils.json_parser import extract_json
        update_data = extract_json(response_text)

        if not update_data:
            raise Exception("Failed to parse AI response as JSON. The model may have generated invalid output.")

        success = update_data.get("success", False)
        summary = update_data.get("summary", "No summary.")
        changes = update_data.get("changes", [])
        
        if progress_callback:
            progress_callback(f"AI Summary: {summary}")

        if not success or not changes:
            if progress_callback:
                progress_callback("No files needed updating based on the prompt.")
            return

        for file_data in changes:
            filename = file_data.get("file")
            content = file_data.get("content", "")
            action = file_data.get("action", "replace")
            
            if not filename:
                continue
                
            if progress_callback:
                progress_callback(f"Saving updates to {filename} ({action})...")
                
            full_file_path = os.path.join(project_folder, filename)
            
            # Ensure subdirectory exists in case AI created a new file in a subdirectory
            os.makedirs(os.path.dirname(full_file_path), exist_ok=True)
            
            # Auto-format before saving
            formatted_content = format_code(content, filename)
            
            mode = 'a' if action == "append" else 'w'
            with open(full_file_path, mode, encoding='utf-8') as f:
                f.write(formatted_content)

        if progress_callback:
            progress_callback("Edit completed successfully.")

    def _gather_project_files(self, project_folder):
        """
        Reads all relevant text files in the project folder.
        We'll do a simple traversal for small projects.
        """
        ignore_dirs = {'.git', 'node_modules', '__pycache__', 'venv', '.env'}
        ignore_exts = {'.png', '.jpg', '.jpeg', '.gif', '.ico', '.pdf', '.zip', '.exe'}
        
        files_content = []
        
        for root, dirs, files in os.walk(project_folder):
            dirs[:] = [d for d in dirs if d not in ignore_dirs]
            
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                if ext in ignore_exts:
                    continue
                    
                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, project_folder)
                
                try:
                    with open(full_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        # Limit large files to prevent token explosion
                        if len(content) > 50000:
                            content = content[:50000] + "\n... [TRUNCATED] ..."
                        files_content.append({
                            "filename": rel_path,
                            "content": content
                        })
                except Exception:
                    pass # Skip unreadable files
                    
        return files_content
