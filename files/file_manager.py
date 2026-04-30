import os

class FileManager:
    def __init__(self):
        self.current_file = None
    
    def get_current_file(self):
        return self.current_file
    
    def set_current_file(self, filepath):
        self.current_file = filepath

    def open_file(self, filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            self.current_file = filepath
            return content
        except Exception as e:
            raise e

    def save_file(self, content, filepath=None):
        target_path = filepath if filepath else self.current_file
        if not target_path:
            raise ValueError("No file selected for saving.")
        
        try:
            with open(target_path, 'w', encoding='utf-8') as f:
                f.write(content)
            self.current_file = target_path
            return target_path
        except Exception as e:
            raise e

    def create_folder(self, parent_dir, folder_name):
        path = os.path.join(parent_dir, folder_name)
        os.makedirs(path, exist_ok=True)
        return path

    def create_file(self, parent_dir, file_name):
        path = os.path.join(parent_dir, file_name)
        with open(path, 'w', encoding='utf-8') as f:
            f.write("")
        return path

    def delete_path(self, path):
        if os.path.isdir(path):
            os.rmdir(path) # only works for empty dirs to be safe
        else:
            os.remove(path)

    def rename_path(self, old_path, new_name):
        parent_dir = os.path.dirname(old_path)
        new_path = os.path.join(parent_dir, new_name)
        os.rename(old_path, new_path)
        if self.current_file == old_path:
            self.current_file = new_path
        return new_path
