import os
from tkinter import messagebox

class FileActions:
    def __init__(self, file_manager, path_helper, editor_callbacks):
        """
        editor_callbacks should be a dict with:
        - open_file: func(path)
        - save_current_file: func(new_path_optional)
        - get_current_file_content: func()
        - print_output: func(msg)
        """
        self.file_manager = file_manager
        self.path_helper = path_helper
        self.editor_callbacks = editor_callbacks

    def execute(self, command_dict):
        if not command_dict:
            self._print("Unknown command. I couldn't understand that.")
            return

        action = command_dict.get("action")
        try:
            handler = getattr(self, f"_{action}", None)
            if handler:
                handler(command_dict)
            else:
                self._print(f"Action '{action}' is not supported yet.")
        except Exception as e:
            self._handle_error(e)

    def _print(self, msg):
        cb = self.editor_callbacks.get("print_output")
        if cb:
            cb(msg)

    def _handle_error(self, e):
        # Convert exceptions to friendly messages
        err_msg = str(e).lower()
        if isinstance(e, FileNotFoundError) or "no such file" in err_msg:
            self._print("Error: That file or folder location does not exist.")
        elif isinstance(e, PermissionError) or "permission denied" in err_msg:
            self._print("Error: Cannot access that location. Permission denied.")
        elif isinstance(e, FileExistsError) or "already exists" in err_msg:
            self._print("Error: A file or folder with that name already exists.")
        elif isinstance(e, ValueError):
            self._print(f"Error: {str(e)}")
        else:
            self._print(f"Error: Operation failed. {str(e)}")

    def _create_file(self, cmd):
        name = self.path_helper.apply_extension(cmd.get("name"), cmd.get("type_hint"))
        location = self.path_helper.resolve_path(cmd.get("location"))
        full_path = os.path.join(location, name)
        
        if os.path.exists(full_path):
            raise FileExistsError()
            
        os.makedirs(location, exist_ok=True)
        content = cmd.get("content") or ""
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        self._print(f"Created file: {full_path}")

    def _create_folder(self, cmd):
        name = cmd.get("name")
        location = self.path_helper.resolve_path(cmd.get("location"))
        full_path = os.path.join(location, name)
        
        if os.path.exists(full_path):
            raise FileExistsError()
            
        os.makedirs(full_path, exist_ok=True)
        self._print(f"Created folder: {full_path}")

    def _delete_file(self, cmd):
        name = cmd.get("name")
        location = self.path_helper.resolve_path(cmd.get("location"))
        
        # If location ends with name, it might be already resolved properly or it might be just location.
        if name in location:
            full_path = location
        else:
            full_path = os.path.join(location, name)
            
        if not os.path.exists(full_path):
            raise FileNotFoundError()
            
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete file:\n{full_path}?"):
            self.file_manager.delete_path(full_path)
            self._print(f"Deleted file: {full_path}")
        else:
            self._print("Delete cancelled.")

    def _delete_folder(self, cmd):
        name = cmd.get("name")
        location = self.path_helper.resolve_path(cmd.get("location"))
        
        if name in location:
            full_path = location
        else:
            full_path = os.path.join(location, name)
            
        if not os.path.exists(full_path):
            raise FileNotFoundError()
            
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete folder and ALL its contents:\n{full_path}?"):
            self.file_manager.delete_path(full_path)
            self._print(f"Deleted folder: {full_path}")
        else:
            self._print("Delete cancelled.")

    def _rename_file(self, cmd):
        old_name = cmd.get("old_name")
        new_name = cmd.get("new_name")
        location = self.path_helper.resolve_path(cmd.get("location"))
        
        old_path = os.path.join(location, old_name)
        if not os.path.exists(old_path):
            raise FileNotFoundError()
            
        self.file_manager.rename_path(old_path, new_name)
        self._print(f"Renamed file to: {new_name}")

    def _rename_folder(self, cmd):
        self._rename_file(cmd) # Logic is the same

    def _move_file(self, cmd):
        name = cmd.get("name")
        source = self.path_helper.resolve_path(cmd.get("source"))
        destination = self.path_helper.resolve_path(cmd.get("destination"))
        
        src_path = os.path.join(source, name)
        dest_path = os.path.join(destination, name)
        
        if not os.path.exists(src_path):
            # Maybe the source is already the full path
            if os.path.exists(source) and os.path.basename(source) == name:
                src_path = source
                dest_path = os.path.join(destination, name)
            else:
                raise FileNotFoundError("Source not found.")
                
        os.makedirs(destination, exist_ok=True)
        self.file_manager.move_file(src_path, dest_path)
        self._print(f"Moved to: {dest_path}")

    def _copy_file(self, cmd):
        name = cmd.get("name")
        source = self.path_helper.resolve_path(cmd.get("source"))
        destination = self.path_helper.resolve_path(cmd.get("destination"))
        
        src_path = os.path.join(source, name)
        dest_path = os.path.join(destination, name)
        
        if not os.path.exists(src_path):
            if os.path.exists(source) and os.path.basename(source) == name:
                src_path = source
            else:
                raise FileNotFoundError()
                
        os.makedirs(destination, exist_ok=True)
        self.file_manager.copy_file(src_path, dest_path)
        self._print(f"Copied to: {dest_path}")

    def _open_file(self, cmd):
        name = cmd.get("name")
        location = self.path_helper.resolve_path(cmd.get("location"))
        
        if name and name in location:
            full_path = location
        elif name:
            full_path = os.path.join(location, name)
        else:
            full_path = location
            
        if not os.path.exists(full_path):
            raise FileNotFoundError()
            
        cb = self.editor_callbacks.get("open_file")
        if cb:
            cb(full_path)
            self._print(f"Opened: {full_path}")

    def _save_file(self, cmd):
        name = cmd.get("name")
        location = self.path_helper.resolve_path(cmd.get("location"))
        
        cb = self.editor_callbacks.get("save_current_file")
        if cb:
            if name:
                full_path = os.path.join(location, name)
                cb(full_path)
                self._print(f"Saved file as: {full_path}")
            else:
                cb(None) # means save current
                self._print("Saved current file.")

    def _overwrite_file(self, cmd):
        name = cmd.get("name")
        location = self.path_helper.resolve_path(cmd.get("location"))
        
        full_path = os.path.join(location, name)
        if not os.path.exists(full_path):
            raise FileNotFoundError()
            
        if messagebox.askyesno("Confirm Overwrite", f"Are you sure you want to overwrite:\n{full_path}?"):
            content = cmd.get("content") or ""
            # If no content specified, maybe overwrite with editor content?
            if not content:
                get_content_cb = self.editor_callbacks.get("get_current_file_content")
                if get_content_cb:
                    content = get_content_cb()
                    
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)
            self._print(f"Overwrote file: {full_path}")
        else:
            self._print("Overwrite cancelled.")
