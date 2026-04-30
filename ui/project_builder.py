import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import os
import threading
import sys

# Hack to import from other modules
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from ai.project_generator import ProjectGenerator
from ai.project_editor import ProjectEditor
from preview.web_preview import WebPreview

class ProjectBuilderWindow(ctk.CTkToplevel):
    def __init__(self, parent, ai_client, file_manager):
        super().__init__(parent)
        self.title("AI Project Builder")
        self.geometry("800x600")
        
        self.parent = parent
        self.ai_client = ai_client
        self.file_manager = file_manager
        
        self.generator = ProjectGenerator(self.ai_client, self.file_manager)
        self.editor = ProjectEditor(self.ai_client, self.file_manager)
        
        self.current_project_path = None
        
        # Bring to front
        self.attributes('-topmost', 1)
        self.after(100, lambda: self.attributes('-topmost', 0))
        
        self._build_ui()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(5, weight=1)

        # 1. Input Area
        input_frame = ctk.CTkFrame(self)
        input_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        input_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(input_frame, text="Prompt:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.prompt_entry = ctk.CTkEntry(input_frame, placeholder_text="e.g. Build a calculator website")
        self.prompt_entry.grid(row=0, column=1, columnspan=2, padx=5, pady=5, sticky="ew")

        ctk.CTkLabel(input_frame, text="Destination:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.dest_entry = ctk.CTkEntry(input_frame, placeholder_text="Choose destination folder...")
        self.dest_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")
        # Default destination to Desktop
        desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
        self.dest_entry.insert(0, desktop_path)
        
        ctk.CTkButton(input_frame, text="Browse", width=80, command=self._browse_dest).grid(row=1, column=2, padx=5, pady=5)

        ctk.CTkLabel(input_frame, text="Project Name:").grid(row=2, column=0, padx=5, pady=5, sticky="e")
        self.name_entry = ctk.CTkEntry(input_frame, placeholder_text="Optional (AI will generate if empty)")
        self.name_entry.grid(row=2, column=1, columnspan=2, padx=5, pady=5, sticky="ew")

        ctk.CTkLabel(input_frame, text="Project Type:").grid(row=3, column=0, padx=5, pady=5, sticky="e")
        self.type_var = tk.StringVar(value="Web App")
        self.type_dropdown = ctk.CTkOptionMenu(input_frame, variable=self.type_var, values=["Web App", "Python App", "JavaScript App"])
        self.type_dropdown.grid(row=3, column=1, sticky="w", padx=5, pady=5)

        # 2. Buttons Area
        btn_frame = ctk.CTkFrame(self)
        btn_frame.grid(row=1, column=0, padx=10, pady=5, sticky="ew")

        self.generate_btn = ctk.CTkButton(btn_frame, text="Generate Project", fg_color="#2EA043", hover_color="#238636", command=self._generate_project)
        self.generate_btn.pack(side="left", padx=5, pady=5)

        self.edit_btn = ctk.CTkButton(btn_frame, text="Edit Existing Project", command=self._edit_project)
        self.edit_btn.pack(side="left", padx=5, pady=5)

        # Separator
        ctk.CTkLabel(btn_frame, text="   |   ").pack(side="left")

        self.open_folder_btn = ctk.CTkButton(btn_frame, text="Open Folder", state="disabled", command=self._open_folder)
        self.open_folder_btn.pack(side="left", padx=5, pady=5)

        self.preview_btn = ctk.CTkButton(btn_frame, text="Preview Project", state="disabled", command=self._preview_project)
        self.preview_btn.pack(side="left", padx=5, pady=5)

        # 3. Output Area
        ctk.CTkLabel(self, text="Status & Progress:").grid(row=4, column=0, padx=10, pady=(10, 0), sticky="w")
        
        self.output_text = ctk.CTkTextbox(self)
        self.output_text.grid(row=5, column=0, padx=10, pady=10, sticky="nsew")
        
        close_btn = ctk.CTkButton(self, text="Close", fg_color="transparent", border_width=1, text_color=("gray10", "#DCE4EE"), command=self.destroy)
        close_btn.grid(row=6, column=0, padx=10, pady=10, sticky="e")

    def _browse_dest(self):
        folder = filedialog.askdirectory(title="Select Destination Folder")
        if folder:
            self.dest_entry.delete(0, tk.END)
            self.dest_entry.insert(0, folder)

    def _log(self, message):
        self.output_text.insert(tk.END, message + "\n")
        self.output_text.see(tk.END)

    def _set_ui_state(self, state):
        self.generate_btn.configure(state=state)
        self.edit_btn.configure(state=state)
        
    def _generate_project(self):
        prompt = self.prompt_entry.get().strip()
        dest = self.dest_entry.get().strip()
        name = self.name_entry.get().strip()
        proj_type = self.type_var.get()
        
        if not prompt:
            messagebox.showwarning("Input Error", "Please enter a prompt.", parent=self)
            return
            
        if not dest or not os.path.exists(dest):
            messagebox.showwarning("Input Error", "Selected destination folder does not exist.", parent=self)
            return

        self._set_ui_state("disabled")
        self.open_folder_btn.configure(state="disabled")
        self.preview_btn.configure(state="disabled")
        self.output_text.delete("1.0", tk.END)
        self._log(f"Starting generation for: '{prompt}'...")

        def _task():
            try:
                def progress_cb(msg):
                    self.after(0, self._log, msg)
                    
                project_path = self.generator.generate_project(prompt, dest, proj_type, name, progress_cb)
                
                self.current_project_path = project_path
                self.after(0, lambda: self.open_folder_btn.configure(state="normal"))
                if proj_type == "Web App":
                    self.after(0, lambda: self.preview_btn.configure(state="normal"))
                    
                self.after(0, lambda: self._log(f"\nSUCCESS: Project created at {project_path}"))
                
                # Automatically set the destination folder to this project for subsequent edits
                self.after(0, lambda: self._update_dest_for_editing(project_path))
                
            except Exception as e:
                self.after(0, lambda: self._log(f"\nERROR: Project creation failed.\n{str(e)}"))
            finally:
                self.after(0, lambda: self._set_ui_state("normal"))

        t = threading.Thread(target=_task)
        t.start()

    def _update_dest_for_editing(self, path):
        self.dest_entry.delete(0, tk.END)
        self.dest_entry.insert(0, path)

    def _edit_project(self):
        prompt = self.prompt_entry.get().strip()
        dest = self.dest_entry.get().strip()
        
        if not prompt:
            messagebox.showwarning("Input Error", "Please enter an edit prompt (e.g. 'Add a dark mode toggle').", parent=self)
            return
            
        if not dest or not os.path.exists(dest):
            messagebox.showwarning("Input Error", "Please select a valid project folder to edit.", parent=self)
            return

        self._set_ui_state("disabled")
        self.output_text.delete("1.0", tk.END)
        self._log(f"Starting edit for: '{prompt}' in {dest}...")

        def _task():
            try:
                def progress_cb(msg):
                    self.after(0, self._log, msg)
                    
                self.editor.edit_project(prompt, dest, progress_cb)
                self.current_project_path = dest
                
                self.after(0, lambda: self.open_folder_btn.configure(state="normal"))
                self.after(0, lambda: self.preview_btn.configure(state="normal"))
                
                self.after(0, lambda: self._log("\nSUCCESS: Project updated."))
            except Exception as e:
                self.after(0, lambda: self._log(f"\nERROR: Edit failed.\n{str(e)}"))
            finally:
                self.after(0, lambda: self._set_ui_state("normal"))

        t = threading.Thread(target=_task)
        t.start()

    def _open_folder(self):
        if self.current_project_path and os.path.exists(self.current_project_path):
            if sys.platform == "win32":
                os.startfile(self.current_project_path)
            elif sys.platform == "darwin":
                import subprocess
                subprocess.Popen(["open", self.current_project_path])
            else:
                import subprocess
                subprocess.Popen(["xdg-open", self.current_project_path])
        else:
            self._log("Cannot open folder. Path is invalid.")

    def _preview_project(self):
        if self.current_project_path:
            try:
                WebPreview.open_preview(self.current_project_path)
                self._log("Opened preview in browser.")
            except Exception as e:
                self._log(f"Preview failed: {str(e)}")
