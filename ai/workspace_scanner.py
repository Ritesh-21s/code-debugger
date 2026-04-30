import os
import json

class WorkspaceScanner:
    def __init__(self):
        pass

    def scan(self, workspace_path):
        if not workspace_path or not os.path.isdir(workspace_path):
            return "No active workspace."

        context = [f"Workspace Path: {workspace_path}"]
        
        # Check files in root
        try:
            files = os.listdir(workspace_path)
            # Filter out some common large dirs for brevity
            visible_files = [f for f in files if f not in ('.git', 'node_modules', '__pycache__', '.venv', 'venv')]
            context.append(f"Root files/folders: {', '.join(visible_files[:20])}")
        except Exception as e:
            return f"Error reading workspace: {str(e)}"

        # Detect Node.js
        package_json_path = os.path.join(workspace_path, "package.json")
        if os.path.isfile(package_json_path):
            context.append("Project Type: Node.js detected (package.json found).")
            try:
                with open(package_json_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    scripts = data.get("scripts", {})
                    if scripts:
                        script_keys = list(scripts.keys())
                        context.append(f"Available npm scripts: {', '.join(script_keys)}")
            except Exception:
                pass

        # Detect Python
        req_path = os.path.join(workspace_path, "requirements.txt")
        if os.path.isfile(req_path):
            context.append("Project Type: Python detected (requirements.txt found).")

        # Main entry points
        entry_points = []
        for file in ["main.py", "app.py", "index.js", "server.js", "manage.py"]:
            if os.path.isfile(os.path.join(workspace_path, file)):
                entry_points.append(file)
                
        if entry_points:
            context.append(f"Potential entry points: {', '.join(entry_points)}")

        return "\n".join(context)
