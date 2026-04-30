import os
import json
import sys

# Allow importing from parent package
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from utils.formatter_engine import format_code


# File extensions we'll skip when scanning
_IGNORE_DIRS = {'.git', 'node_modules', '__pycache__', 'venv', '.env', '.venv'}
_IGNORE_EXTS = {'.png', '.jpg', '.jpeg', '.gif', '.ico', '.pdf', '.zip', '.exe',
                '.dll', '.pyc', '.pyd', '.so', '.db', '.sqlite'}
_MAX_FILE_BYTES = 50_000  # truncate huge files to stay within token limits


class CodeEditor:
    """
    AI-powered code editing engine.

    Accepts a natural language prompt and either:
      - Edits a single specified file  (when target_file is given)
      - Scans the whole workspace and edits whatever needs changing  (no target_file)

    The AI is expected to return:
        {"updated_files": [{"filename": "relative/or/absolute/path", "content": "..."}]}
    """

    def __init__(self, ai_client, print_callback=None, reload_callback=None):
        """
        Parameters
        ----------
        ai_client       : AIClient instance
        print_callback  : func(str)  — writes status messages to the bottom panel
        reload_callback : func(str)  — called with a file path after saving;
                          should reload the file in the editor if it's currently open
        """
        self.ai_client = ai_client
        self._print = print_callback or (lambda msg: print(msg))
        self._reload = reload_callback or (lambda path: None)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def edit(self, prompt, workspace_root, target_file=None):
        """
        Entry point.  Decides whether to do a single-file or full-project edit.

        Parameters
        ----------
        prompt         : str  — the user's natural language request
        workspace_root : str  — root directory of the currently open project
        target_file    : str | None — filename (or relative/absolute path) the
                         user explicitly mentioned.  If None, scans the whole
                         workspace.
        """
        if target_file:
            self._edit_single_file(prompt, workspace_root, target_file)
        else:
            self._edit_project(prompt, workspace_root)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _edit_single_file(self, prompt, workspace_root, target_file):
        """Read one file, ask the AI to edit it, write it back."""

        # Resolve the path — the user might give just a filename or a full path
        resolved = self._resolve_file(target_file, workspace_root)
        if not resolved:
            self._print(f"❌ Could not find '{target_file}' in the workspace.")
            return

        self._print(f"📂 Reading file: {os.path.basename(resolved)} ...")

        try:
            with open(resolved, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            self._print(f"❌ Failed to read file: {e}")
            return

        if len(content) > _MAX_FILE_BYTES:
            content = content[:_MAX_FILE_BYTES] + "\n... [TRUNCATED] ..."

        file_info = [{"filename": os.path.basename(resolved), "content": content}]
        self._print("🤖 AI is analyzing and editing the file...")
        self._apply_ai_edits(prompt, file_info, workspace_root, base_path=os.path.dirname(resolved))

    def _edit_project(self, prompt, workspace_root):
        """Scan the whole workspace, send all files to the AI, write back changes."""

        if not os.path.isdir(workspace_root):
            self._print("❌ Workspace folder does not exist or is not set. Open a folder first.")
            return

        self._print("📂 Scanning workspace files...")
        file_infos = self._gather_files(workspace_root)

        if not file_infos:
            self._print("❌ No readable text files found in the workspace.")
            return

        self._print(f"🤖 AI is analyzing {len(file_infos)} file(s) and applying changes...")
        self._apply_ai_edits(prompt, file_infos, workspace_root, base_path=workspace_root)

    def _apply_ai_edits(self, prompt, file_infos, workspace_root, base_path):
        """Send files + prompt to the AI, parse the response, write updated files."""

        system_prompt = (
            "You are an expert software developer. "
            "You are given the contents of one or more project files and a user's request to modify the code. "
            "You MUST respond ONLY with a valid JSON object. Do NOT include markdown fences or explanations. "
            "The JSON must have this structure:\n"
            "{\n"
            "  \"updated_files\": [\n"
            "    {\"filename\": \"relative/path/to/file.ext\", \"content\": \"... full updated content ...\"}\n"
            "  ]\n"
            "}\n\n"
            "Rules:\n"
            "1. Only include files that actually need changes.\n"
            "2. Output the COMPLETE file content, not snippets or diffs.\n"
            "3. Preserve all existing logic that is unrelated to the request.\n"
            "4. Make the change the user asked for accurately and completely.\n"
            "5. Use the same filename as provided in the input."
        )

        user_prompt = f"User Request: {prompt}\n\nFiles:\n"
        for fi in file_infos:
            user_prompt += f"\n--- {fi['filename']} ---\n{fi['content']}\n"

        try:
            raw = self.ai_client.generate_completion(
                system_prompt, user_prompt, max_tokens=8000, temperature=0.3
            )
        except Exception as e:
            self._print(f"❌ AI request failed: {e}")
            return

        # Strip markdown code fences just in case
        raw = raw.strip()
        for fence in ("```json", "```"):
            if raw.startswith(fence):
                raw = raw[len(fence):]
        if raw.endswith("```"):
            raw = raw[:-3]
        raw = raw.strip()

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            self._print("❌ AI returned an invalid response. Please try rephrasing your request.")
            return

        updated_files = data.get("updated_files", [])
        if not updated_files:
            self._print("ℹ️ No changes were needed for that request.")
            return

        saved_count = 0
        for fu in updated_files:
            fname = fu.get("filename", "").strip()
            new_content = fu.get("content", "")

            if not fname:
                continue

            # Try to resolve where to save it
            full_path = self._resolve_save_path(fname, base_path, workspace_root)
            if not full_path:
                self._print(f"⚠️  Skipping unresolvable path: {fname}")
                continue

            try:
                os.makedirs(os.path.dirname(full_path), exist_ok=True)
                formatted = format_code(new_content, fname)
                with open(full_path, 'w', encoding='utf-8') as f:
                    f.write(formatted)
                self._print(f"✅ Updated: {os.path.relpath(full_path, workspace_root)}")
                self._reload(full_path)
                saved_count += 1
            except Exception as e:
                self._print(f"❌ Failed to save {fname}: {e}")

        if saved_count:
            self._print(f"\n🎉 Done! {saved_count} file(s) updated.")
        else:
            self._print("⚠️  Changes were generated but could not be saved.")

    # ------------------------------------------------------------------
    # Path utilities
    # ------------------------------------------------------------------

    def _gather_files(self, root):
        """Walk the directory tree and collect readable text file contents."""
        results = []
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in _IGNORE_DIRS]
            for fname in files:
                if os.path.splitext(fname)[1].lower() in _IGNORE_EXTS:
                    continue
                full = os.path.join(dirpath, fname)
                rel = os.path.relpath(full, root)
                try:
                    with open(full, 'r', encoding='utf-8') as f:
                        content = f.read()
                    if len(content) > _MAX_FILE_BYTES:
                        content = content[:_MAX_FILE_BYTES] + "\n... [TRUNCATED] ..."
                    results.append({"filename": rel, "content": content})
                except Exception:
                    pass  # skip unreadable files
        return results

    def _resolve_file(self, target, workspace_root):
        """
        Try to find a file given a name or partial path.
        Searches: absolute → relative to workspace → walk entire workspace.
        """
        # Absolute path
        if os.path.isabs(target) and os.path.isfile(target):
            return target

        # Relative to workspace
        candidate = os.path.join(workspace_root, target)
        if os.path.isfile(candidate):
            return candidate

        # Walk and match by basename
        basename = os.path.basename(target).lower()
        for dirpath, dirs, files in os.walk(workspace_root):
            dirs[:] = [d for d in dirs if d not in _IGNORE_DIRS]
            for fname in files:
                if fname.lower() == basename:
                    return os.path.join(dirpath, fname)

        return None

    def _resolve_save_path(self, filename, base_path, workspace_root):
        """
        Determine the absolute save path for a file returned by the AI.
        Handles: absolute paths, relative to base_path, relative to workspace.
        """
        if os.path.isabs(filename):
            return filename

        # Relative to base_path (most common when editing a single file)
        candidate = os.path.join(base_path, filename)
        if os.path.isfile(candidate):
            return candidate

        # Relative to workspace root
        candidate2 = os.path.join(workspace_root, filename)
        if os.path.isfile(candidate2):
            return candidate2

        # The AI might be creating a new file — default to workspace root
        return os.path.join(workspace_root, filename)
