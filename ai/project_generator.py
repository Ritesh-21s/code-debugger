import json
import os
import sys

# Hack to import from other modules
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from ai.ai_client import AIClient
from files.file_manager import FileManager
from utils.formatter_engine import format_code

class ProjectGenerator:
    def __init__(self, ai_client: AIClient, file_manager: FileManager):
        self.ai_client = ai_client
        self.file_manager = file_manager

    def generate_project(self, prompt, destination_folder, project_type, project_name=None, progress_callback=None, model_override=None):
        """
        Generates a small project based on a prompt.
        """
        if progress_callback:
            progress_callback("Understanding prompt...")
            
        system_prompt = (
            "You are an expert software architect and developer. "
            "You are tasked with generating a complete, working small project based on a single prompt. "
            f"The project type is '{project_type}'. "
            "You MUST respond ONLY with a valid JSON object in this exact format:\n"
            "{\n"
            "  \"success\": true,\n"
            "  \"summary\": \"Short description of the project\",\n"
            "  \"project_name\": \"GeneratedProjectName\",\n"
            "  \"changes\": [\n"
            "    {\n"
            "      \"file\": \"index.html\",\n"
            "      \"action\": \"create\",\n"
            "      \"content\": \"<!DOCTYPE html>...\"\n"
            "    }\n"
            "  ]\n"
            "}\n\n"
            "RULES:\n"
            "1. The code MUST be clean, working, and fully functional.\n"
            "2. Ensure all generated files link to each other correctly (e.g. HTML links to CSS).\n"
            "3. Do not generate placeholders, give complete implementations.\n"
            "4. Make web projects visually appealing and responsive by default.\n"
            "5. Do NOT output reasoning, explanations, markdown fences (```json), or <think> tags. Only RAW JSON."
        )

        user_prompt = f"Prompt: {prompt}"
        if project_name:
            user_prompt += f"\nRequested Project Name: {project_name}"

        if progress_callback:
            progress_callback("Generating project structure and code (this may take a minute)...")
            
        response_text = self.ai_client.generate_completion(system_prompt, user_prompt, max_tokens=4000, temperature=0.7, model=model_override)

        # Robust extraction
        from utils.json_parser import extract_json
        project_data = extract_json(response_text)

        if not project_data:
            raise Exception("Failed to parse AI response as JSON. The model may have generated invalid output.")

        success = project_data.get("success", False)
        if not success:
            summary = project_data.get("summary", "Generation failed.")
            raise Exception(f"AI declined to generate project: {summary}")

        final_project_name = project_data.get("project_name", project_name or "GeneratedProject")
        
        # Ensure safe folder name
        final_project_name = "".join(c for c in final_project_name if c.isalnum() or c in (' ', '.', '_', '-')).strip()
        
        # Create folder
        if progress_callback:
            progress_callback(f"Creating folder {final_project_name}...")
            
        # Check if folder exists
        project_path = os.path.join(destination_folder, final_project_name)
        counter = 1
        original_project_path = project_path
        while os.path.exists(project_path):
            project_path = f"{original_project_path}_{counter}"
            counter += 1
            
        os.makedirs(project_path, exist_ok=True)

        changes = project_data.get("changes", [])
        
        for file_data in changes:
            filename = file_data.get("file")
            content = file_data.get("content", "")
            
            if not filename:
                continue
                
            if progress_callback:
                progress_callback(f"Generating {filename}...")
                
            # Create subdirectories if needed based on filename (e.g. "css/style.css")
            file_dir = os.path.dirname(filename)
            if file_dir:
                os.makedirs(os.path.join(project_path, file_dir), exist_ok=True)
                
            full_file_path = os.path.join(project_path, filename)
            
            # Auto-format before saving
            formatted_content = format_code(content, filename)
            
            with open(full_file_path, 'w', encoding='utf-8') as f:
                f.write(formatted_content)

        if progress_callback:
            progress_callback("Completed successfully.")
            
        return project_path
