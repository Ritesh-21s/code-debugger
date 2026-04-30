import os
import glob

class ContextReader:
    """
    Reads the workspace to provide context for AI operations.
    Particularly useful for finding where to apply UI changes or fixes
    without needing the user to specify literal file names.
    """
    def __init__(self, workspace_root):
        self.workspace_root = workspace_root

    def read_project_context(self, file_extensions=None, max_files=20, max_file_size=50000):
        """
        Reads the most relevant files in the workspace to build a context string.
        """
        if not file_extensions:
            file_extensions = ['.html', '.css', '.js', '.py', '.jsx', '.ts', '.tsx']
            
        context = ""
        file_count = 0
        
        for root, dirs, files in os.walk(self.workspace_root):
            # Ignore common build/dependency directories
            dirs[:] = [d for d in dirs if d not in ('node_modules', '.git', '__pycache__', 'venv', 'env', 'build', 'dist')]
            
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                if ext in file_extensions:
                    filepath = os.path.join(root, file)
                    try:
                        # Skip large files
                        if os.path.getsize(filepath) > max_file_size:
                            continue
                            
                        with open(filepath, 'r', encoding='utf-8') as f:
                            content = f.read()
                            
                        rel_path = os.path.relpath(filepath, self.workspace_root)
                        context += f"\n--- File: {rel_path} ---\n{content}\n"
                        file_count += 1
                        
                        if file_count >= max_files:
                            break
                    except Exception:
                        pass
                        
            if file_count >= max_files:
                break
                
        return context

    def find_file_by_name(self, filename):
        """
        Attempts to locate a file by name within the workspace.
        """
        for root, _, files in os.walk(self.workspace_root):
            for file in files:
                if file.lower() == filename.lower():
                    return os.path.join(root, file)
        return None
