import os
from pathlib import Path

class PathHelper:
    def __init__(self, get_workspace_root_callback):
        # Callback to get the current workspace or project folder
        self.get_workspace_root_callback = get_workspace_root_callback
        
        self.special_dirs = {
            "desktop": os.path.join(os.path.expanduser("~"), "Desktop"),
            "documents": os.path.join(os.path.expanduser("~"), "Documents"),
            "downloads": os.path.join(os.path.expanduser("~"), "Downloads"),
        }

        self.extension_map = {
            "python": ".py",
            "html": ".html",
            "javascript": ".js",
            "js": ".js",
            "css": ".css",
            "java": ".java",
            "cpp": ".cpp",
            "c++": ".cpp",
            "text": ".txt",
            "json": ".json",
            "csv": ".csv"
        }

    def resolve_path(self, path_str):
        """Resolves a natural language path to an absolute path."""
        if not path_str or str(path_str).strip().lower() in ["none", "null"]:
            return self.get_workspace_root_callback() or os.getcwd()
            
        path_str = path_str.strip()
        lower_path = path_str.lower()

        # Check special direct matches
        if lower_path in self.special_dirs:
            return self.special_dirs[lower_path]
            
        if lower_path in ["current folder", "current project", "here", "."]:
            root = self.get_workspace_root_callback()
            return root if root else os.getcwd()

        # Handle combinations like "Desktop/AI" or "Documents/Project"
        parts = path_str.replace("\\", "/").split("/")
        first_part = parts[0].lower()
        
        if first_part in self.special_dirs:
            base_path = self.special_dirs[first_part]
            if len(parts) > 1:
                return os.path.join(base_path, *parts[1:])
            return base_path
            
        if first_part in ["current folder", "current project"]:
            base_path = self.get_workspace_root_callback() or os.getcwd()
            if len(parts) > 1:
                return os.path.join(base_path, *parts[1:])
            return base_path

        # Handle drive letters (e.g., "D drive/folder" or "D:/folder")
        if lower_path.startswith("d drive"):
            base = "D:\\"
            rest = path_str[7:].strip(" /\\")
            return os.path.join(base, rest) if rest else base
        if lower_path.startswith("e drive"):
            base = "E:\\"
            rest = path_str[7:].strip(" /\\")
            return os.path.join(base, rest) if rest else base

        # Check if it's already an absolute path
        if os.path.isabs(path_str):
            return path_str

        # If it's none of the above, assume it's relative to the workspace
        root = self.get_workspace_root_callback()
        if root:
            return os.path.join(root, path_str)
            
        return os.path.abspath(path_str)

    def apply_extension(self, filename, file_type_hint=None):
        """Applies extension to filename if missing, based on hint or self mapping."""
        if "." in filename:
            return filename # already has extension
            
        if file_type_hint:
            hint_lower = file_type_hint.lower()
            if hint_lower in self.extension_map:
                return filename + self.extension_map[hint_lower]
                
        # Default to txt if completely unknown and no extension
        # Alternatively, leave it extensionless. Let's return as is if no hint.
        return filename
