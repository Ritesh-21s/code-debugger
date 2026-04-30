import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
import os
import shutil

class FileExplorer(ctk.CTkFrame):
    def __init__(self, master, on_file_select=None, **kwargs):
        super().__init__(master, **kwargs)
        self.on_file_select = on_file_select
        
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Title
        self.title_label = ctk.CTkLabel(self, text="Explorer", font=("Inter", 14, "bold"))
        self.title_label.grid(row=0, column=0, padx=10, pady=(10, 5), sticky="w")

        # Treeview (we use ttk.Treeview because customtkinter does not have a native treeview)
        self.tree = ttk.Treeview(self, show="tree")
        self.tree.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        
        # Style treeview to match dark theme better
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#2b2b2b", foreground="white", fieldbackground="#2b2b2b", borderwidth=0)
        style.map('Treeview', background=[('selected', '#007acc')])

        # Context Menu
        self.context_menu = tk.Menu(self, tearoff=0, bg="#2b2b2b", fg="white")
        self.context_menu.add_command(label="New File", command=self._on_new_file)
        self.context_menu.add_command(label="New Folder", command=self._on_new_folder)
        self.context_menu.add_command(label="Rename", command=self._on_rename)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Copy", command=self._on_copy)
        self.context_menu.add_command(label="Paste", command=self._on_paste)
        self.context_menu.add_command(label="Copy Path", command=self._on_copy_path)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Delete", command=self._on_delete)

        # Bindings
        self.tree.bind('<<TreeviewSelect>>', self._on_select)
        if os.name == 'nt':
            self.tree.bind('<Button-3>', self._show_context_menu)
        else:
            self.tree.bind('<Button-2>', self._show_context_menu)
            
        self.workspace_path = os.getcwd()
        self.clipboard_path = None
        self.populate_tree()

    def populate_tree(self):
        self.tree.delete(*self.tree.get_children())
        root_node = self.tree.insert("", "end", text=os.path.basename(self.workspace_path), open=True, values=(self.workspace_path, "dir"))
        self._process_directory(root_node, self.workspace_path)

    def _process_directory(self, parent, path):
        try:
            items = os.listdir(path)
            # Sort dirs first, then files
            dirs = [i for i in items if os.path.isdir(os.path.join(path, i))]
            files = [i for i in items if not os.path.isdir(os.path.join(path, i))]
            
            for item in sorted(dirs):
                item_path = os.path.join(path, item)
                node = self.tree.insert(parent, "end", text=item, values=(item_path, "dir"))
                # Just add dummy, we can do lazy loading later if needed
                self.tree.insert(node, "end") 
                
            for item in sorted(files):
                if item.endswith('.pyc') or item == '__pycache__': continue
                item_path = os.path.join(path, item)
                self.tree.insert(parent, "end", text=item, values=(item_path, "file"))
        except PermissionError:
            pass

    # Basic expanding logic for lazy load (simplified for prototype)
    def _on_select(self, event):
        selected_item = self.tree.selection()
        if not selected_item: return
        item = selected_item[0]
        values = self.tree.item(item, "values")
        if not values: return
        
        path, item_type = values[0], values[1]
        
        if item_type == "dir":
            # Expansion logic (lazy load can replace dummy)
            self.tree.delete(*self.tree.get_children(item))
            self._process_directory(item, path)
        elif item_type == "file":
            if self.on_file_select:
                self.on_file_select(path)

    def _show_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
        else:
            if self.tree.selection():
                self.tree.selection_remove(*self.tree.selection())
        self.context_menu.tk_popup(event.x_root, event.y_root)

    def _get_selected_path_and_type(self):
        selected_item = self.tree.selection()
        if not selected_item: return None, None
        item = selected_item[0]
        values = self.tree.item(item, "values")
        if not values: return None, None
        return values[0], values[1]

    def _on_new_file(self):
        path, item_type = self._get_selected_path_and_type()
        if not path:
            path = self.workspace_path
        elif item_type == "file":
            path = os.path.dirname(path)
            
        dialog = ctk.CTkInputDialog(text="Enter file name:", title="New File")
        file_name = dialog.get_input()
        if file_name:
            full_path = os.path.join(path, file_name)
            try:
                with open(full_path, 'w') as f:
                    pass
                self.populate_tree()
            except Exception as e:
                messagebox.showerror("Error", f"Could not create file: {e}")

    def _on_new_folder(self):
        path, item_type = self._get_selected_path_and_type()
        if not path:
            path = self.workspace_path
        elif item_type == "file":
            path = os.path.dirname(path)
            
        dialog = ctk.CTkInputDialog(text="Enter folder name:", title="New Folder")
        folder_name = dialog.get_input()
        if folder_name:
            full_path = os.path.join(path, folder_name)
            try:
                os.makedirs(full_path)
                self.populate_tree()
            except Exception as e:
                messagebox.showerror("Error", f"Could not create folder: {e}")

    def _on_rename(self):
        path, _ = self._get_selected_path_and_type()
        if not path: return
        
        current_name = os.path.basename(path)
        dialog = ctk.CTkInputDialog(text="Enter new name:", title="Rename")
        new_name = dialog.get_input()
        
        if new_name and new_name != current_name:
            new_path = os.path.join(os.path.dirname(path), new_name)
            try:
                os.rename(path, new_path)
                self.populate_tree()
            except Exception as e:
                messagebox.showerror("Error", f"Could not rename: {e}")

    def _on_copy(self):
        path, _ = self._get_selected_path_and_type()
        if path:
            self.clipboard_path = path

    def _on_paste(self):
        if not getattr(self, 'clipboard_path', None) or not os.path.exists(self.clipboard_path):
            return
            
        dest_path, item_type = self._get_selected_path_and_type()
        if not dest_path:
            dest_path = self.workspace_path
        elif item_type == "file":
            dest_path = os.path.dirname(dest_path)
            
        name = os.path.basename(self.clipboard_path)
        new_path = os.path.join(dest_path, name)
        
        counter = 1
        while os.path.exists(new_path):
            base, ext = os.path.splitext(name)
            new_path = os.path.join(dest_path, f"{base}_{counter}{ext}")
            counter += 1
            
        try:
            if os.path.isdir(self.clipboard_path):
                shutil.copytree(self.clipboard_path, new_path)
            else:
                shutil.copy2(self.clipboard_path, new_path)
            self.populate_tree()
        except Exception as e:
            messagebox.showerror("Error", f"Could not paste: {e}")

    def _on_copy_path(self):
        path, _ = self._get_selected_path_and_type()
        if path:
            self.clipboard_clear()
            self.clipboard_append(path)
            self.update()

    def _on_delete(self):
        path, _ = self._get_selected_path_and_type()
        if not path: return
        
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{os.path.basename(path)}'?"):
            try:
                if os.path.isdir(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)
                self.populate_tree()
            except Exception as e:
                messagebox.showerror("Error", f"Could not delete: {e}")
