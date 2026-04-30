import os
import shutil

class PatchManager:
    """
    Manages safe file editing, backups, and undo operations.
    """
    def __init__(self, workspace_root):
        self.workspace_root = workspace_root
        self.backup_dir = os.path.join(self.workspace_root, ".aipad_backups")
        self.history = []  # Stack of (filepath, backup_filepath)
        
        if not os.path.exists(self.backup_dir):
            try:
                os.makedirs(self.backup_dir, exist_ok=True)
            except Exception:
                pass # Fail silently if no permission, backups just won't work

    def _get_backup_path(self, filepath):
        rel_path = os.path.relpath(filepath, self.workspace_root)
        # Flatten the path for the backup dir
        flat_name = rel_path.replace(os.sep, "_").replace("/", "_")
        return os.path.join(self.backup_dir, f"{flat_name}.bak")

    def backup_file(self, filepath):
        """
        Creates a backup of the file before modification.
        """
        if not os.path.exists(filepath):
            return False
            
        backup_path = self._get_backup_path(filepath)
        try:
            shutil.copy2(filepath, backup_path)
            self.history.append((filepath, backup_path))
            return True
        except Exception as e:
            print(f"Failed to backup {filepath}: {e}")
            return False

    def apply_patch(self, filepath, new_content, action="replace"):
        """
        Backs up the file and applies the new content.
        Supports auto-formatting before saving.
        """
        # Ensure directories exist if this is a new file
        if action == "create":
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
        if os.path.exists(filepath):
            self.backup_file(filepath)
            
        # Format the code intelligently based on extension
        from utils.formatter_engine import format_code
        formatted_content = format_code(new_content, filepath)
            
        try:
            mode = 'a' if action == "append" else 'w'
            with open(filepath, mode, encoding='utf-8') as f:
                f.write(formatted_content)
            return True
        except Exception as e:
            print(f"Failed to apply patch to {filepath}: {e}")
            return False

    def undo_last_edit(self):
        """
        Restores the last backed up file.
        Returns the path of the restored file, or None if no history.
        """
        if not self.history:
            return None
            
        filepath, backup_path = self.history.pop()
        
        if os.path.exists(backup_path):
            try:
                shutil.copy2(backup_path, filepath)
                return filepath
            except Exception as e:
                print(f"Failed to undo {filepath}: {e}")
                return None
        return None
