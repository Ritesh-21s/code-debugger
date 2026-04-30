import json
import os
import sys

# Hack to import from other modules
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from ai.project_generator import ProjectGenerator
from ai.project_editor import ProjectEditor
from ai.code_fixer import CodeFixer
from utils.context_reader import ContextReader
from utils.patch_manager import PatchManager

class QwenEngine:
    """
    The orchestrator for all advanced coding operations, 
    strictly utilizing the qwen/qwen3-32b model.
    """
    def __init__(self, ai_client, file_manager):
        self.ai_client = ai_client
        self.file_manager = file_manager
        
        self.generator = ProjectGenerator(self.ai_client, self.file_manager)
        self.editor = ProjectEditor(self.ai_client, self.file_manager)
        self.code_fixer = CodeFixer(self.ai_client)

    def generate_project(self, prompt, destination_folder, project_type, project_name=None, progress_callback=None):
        """
        Builds a project from scratch. Forces the Qwen model.
        """
        # Note: The project generator uses `model=None` by default unless we pass it,
        # but since we're refactoring it shortly, we'll pass model override.
        return self.generator.generate_project(
            prompt, destination_folder, project_type, project_name, 
            progress_callback=progress_callback,
            model_override="qwen/qwen3-32b"
        )

    def fix_code(self, filepath, error_message=None, progress_callback=None):
        """
        Fixes the code in a given file.
        """
        if progress_callback:
            progress_callback(f"Analyzing {os.path.basename(filepath)} with Qwen Engine...")
            
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                
            fixed_code, explanation = self.code_fixer.analyze_and_fix(content, filepath, error_message)
            
            if progress_callback:
                progress_callback(f"Fix explanation: {explanation}")
                
            return fixed_code
        except Exception as e:
            if progress_callback:
                progress_callback(f"Error fixing code: {e}")
            return None

    def intelligent_edit(self, prompt, workspace_root, patch_manager: PatchManager, progress_callback=None):
        """
        Reads context intelligently without relying on literal filenames,
        finds the right file, generates a patch, and applies it safely.
        """
        if progress_callback:
            progress_callback("Reading workspace context...")
            
        context_reader = ContextReader(workspace_root)
        context = context_reader.read_project_context()
        
        system_prompt = (
            "You are an expert Qwen architecture engine. "
            "You are given a user request to modify a project, and the context of the current files. "
            "1. Analyze the workspace context to find the relevant files to modify.\n"
            "2. Generate the complete, updated content for each file.\n"
            "3. You MUST respond ONLY with a valid JSON object in this exact format:\n"
            "{\n"
            "  \"success\": true,\n"
            "  \"summary\": \"Short description of what changed\",\n"
            "  \"changes\": [\n"
            "    {\n"
            "      \"file\": \"relative/path/to/target.py\",\n"
            "      \"action\": \"replace\",\n"
            "      \"content\": \"<complete updated file content>\"\n"
            "    }\n"
            "  ]\n"
            "}\n\n"
            "IMPORTANT RULES:\n"
            "- Do NOT return explanations, reasoning, markdown fences (e.g. ```json), or <think> tags.\n"
            "- If no changes are needed, return success: true and an empty changes array.\n"
            "- If the request is unclear, return success: false and an empty changes array.\n"
            "- Supported actions are 'replace', 'create', 'append'.\n"
            "- Output RAW JSON ONLY."
        )
        
        user_prompt = f"User Request: {prompt}\n\nWorkspace Context:\n{context}\n\nPlease generate the JSON response."
        
        if progress_callback:
            progress_callback("Analyzing request and generating changes using Qwen...")
            
        response = self.ai_client.generate_completion(
            system_prompt, user_prompt, max_tokens=4000, temperature=0.2, model="qwen/qwen3-32b"
        )
        
        from utils.json_parser import extract_json
        result = extract_json(response)

        if not result:
            if progress_callback:
                progress_callback("Failed to parse AI output. Ensure it returned valid JSON.")
            return {"success": False, "summary": "Failed to parse AI response format.", "changes": []}

        success = result.get("success", False)
        summary = result.get("summary", "No summary provided.")
        changes = result.get("changes", [])

        if not success:
            if progress_callback:
                progress_callback(f"Edit failed/aborted: {summary}")
            return result

        if not changes:
            if progress_callback:
                progress_callback(f"No files changed: {summary}")
            return result

        # Apply patches
        all_applied = True
        for change in changes:
            target_file = change.get("file")
            action = change.get("action", "replace")
            new_content = change.get("content")
            
            if not target_file or not new_content:
                continue
                
            absolute_target = os.path.join(workspace_root, target_file)
            
            # Use ContextReader to find the file if path is weird
            if not os.path.exists(absolute_target) and action != "create":
                found = context_reader.find_file_by_name(target_file)
                if found:
                    absolute_target = found
            
            if progress_callback:
                progress_callback(f"Applying '{action}' to {target_file}...")
                
            patch_success = patch_manager.apply_patch(absolute_target, new_content, action=action)
            if not patch_success:
                all_applied = False
                
        if progress_callback:
            if all_applied:
                progress_callback(f"Success: {summary}")
            else:
                progress_callback("Finished with some errors while applying files.")
                
        return result
