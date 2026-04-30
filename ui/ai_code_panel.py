import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import os
import threading
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from ai.qwen_engine import QwenEngine
from utils.patch_manager import PatchManager
from preview.web_preview import WebPreview

class AICodePanel(ctk.CTkToplevel):
    def __init__(self, parent, ai_client, file_manager, get_workspace_root_callback):
        super().__init__(parent)
        self.title("AI Code Editing (Powered by Qwen)")
        self.geometry("850x650")
        
        self.parent = parent
        self.ai_client = ai_client
        self.file_manager = file_manager
        self.get_workspace_root = get_workspace_root_callback
        
        # Instantiate the advanced engine
        self.qwen_engine = QwenEngine(self.ai_client, self.file_manager)
        
        # Initialize patch manager for the current workspace
        workspace_root = self.get_workspace_root()
        self.patch_manager = PatchManager(workspace_root)
        
        # Bring to front
        self.attributes('-topmost', 1)
        self.after(100, lambda: self.attributes('-topmost', 0))
        
        self._build_ui()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # 1. Input Area
        input_frame = ctk.CTkFrame(self)
        input_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        input_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(input_frame, text="Request:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.prompt_entry = ctk.CTkEntry(input_frame, placeholder_text="e.g. Change calculator width to 50% or Fix my JavaScript bug")
        self.prompt_entry.grid(row=0, column=1, columnspan=2, padx=5, pady=5, sticky="ew")

        ctk.CTkLabel(input_frame, text="Project Type:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.type_var = tk.StringVar(value="Web App")
        self.type_dropdown = ctk.CTkOptionMenu(input_frame, variable=self.type_var, values=["Web App", "Python App", "JavaScript App"])
        self.type_dropdown.grid(row=1, column=1, sticky="w", padx=5, pady=5)

        # 2. Buttons Area
        btn_frame = ctk.CTkFrame(self)
        btn_frame.grid(row=1, column=0, padx=10, pady=5, sticky="ew")

        self.apply_btn = ctk.CTkButton(btn_frame, text="Apply Changes (Intelligent)", fg_color="#8b5cf6", hover_color="#7c3aed", command=self._apply_changes)
        self.apply_btn.pack(side="left", padx=5, pady=5)

        self.generate_btn = ctk.CTkButton(btn_frame, text="Generate Project", command=self._generate_project)
        self.generate_btn.pack(side="left", padx=5, pady=5)
        
        self.fix_btn = ctk.CTkButton(btn_frame, text="Fix Current File", command=self._fix_current_file)
        self.fix_btn.pack(side="left", padx=5, pady=5)

        # Separator
        ctk.CTkLabel(btn_frame, text="   |   ").pack(side="left")

        self.undo_btn = ctk.CTkButton(btn_frame, text="Undo Last Edit", fg_color="#ef4444", hover_color="#dc2626", command=self._undo_edit)
        self.undo_btn.pack(side="left", padx=5, pady=5)

        self.preview_btn = ctk.CTkButton(btn_frame, text="Preview", command=self._preview_project)
        self.preview_btn.pack(side="left", padx=5, pady=5)

        # 3. Output Area
        ctk.CTkLabel(self, text="Execution Log:").grid(row=2, column=0, padx=10, pady=(10, 0), sticky="w")
        
        self.output_text = ctk.CTkTextbox(self)
        self.output_text.grid(row=3, column=0, padx=10, pady=10, sticky="nsew")
        
        close_btn = ctk.CTkButton(self, text="Close", fg_color="transparent", border_width=1, text_color=("gray10", "#DCE4EE"), command=self.destroy)
        close_btn.grid(row=4, column=0, padx=10, pady=10, sticky="e")

    def _log(self, message):
        self.output_text.insert(tk.END, message + "\n")
        self.output_text.see(tk.END)

    def _set_ui_state(self, state):
        self.apply_btn.configure(state=state)
        self.generate_btn.configure(state=state)
        self.fix_btn.configure(state=state)
        
    def _apply_changes(self):
        prompt = self.prompt_entry.get().strip()
        if not prompt:
            messagebox.showwarning("Input Error", "Please enter a request.")
            return

        workspace = self.get_workspace_root()
        if not workspace or not os.path.exists(workspace):
            messagebox.showerror("Error", "No valid workspace open. Please open a folder first.")
            return

        self._set_ui_state("disabled")
        self.output_text.delete("1.0", tk.END)
        self._log(f"Starting Intelligent Edit: '{prompt}'...")

        def _task():
            def progress_cb(msg):
                self.after(0, self._log, msg)
                
            result = self.qwen_engine.intelligent_edit(prompt, workspace, self.patch_manager, progress_cb)
            
            # Result is now the JSON dictionary
            if result and isinstance(result, dict):
                success = result.get("success", False)
                summary = result.get("summary", "Done.")
                
                # Update UI with the summary directly from the AI
                self.after(0, lambda: self._log(f"\nAI Summary: {summary}"))
                
                # Auto-preview if successful
                if success:
                    self.after(0, self._preview_project)
            
            # Reload currently open file in editor if it was modified
            self.after(0, self._notify_parent_reload)
            self.after(0, lambda: self._set_ui_state("normal"))

        threading.Thread(target=_task, daemon=True).start()

    def _generate_project(self):
        prompt = self.prompt_entry.get().strip()
        if not prompt:
            messagebox.showwarning("Input Error", "Please enter a prompt.")
            return

        workspace = self.get_workspace_root()
        if not workspace:
            workspace = filedialog.askdirectory(title="Select Destination Folder")
            if not workspace: return
            
        proj_type = self.type_var.get()

        self._set_ui_state("disabled")
        self.output_text.delete("1.0", tk.END)
        self._log(f"Starting Project Generation: '{prompt}' in {workspace}...")

        def _task():
            try:
                def progress_cb(msg):
                    self.after(0, self._log, msg)
                    
                path = self.qwen_engine.generate_project(prompt, workspace, proj_type, progress_callback=progress_cb)
                
                self.after(0, lambda: self._log(f"\nSUCCESS: Project created at {path}"))
                self.after(0, self.parent.sidebar.populate_tree)  # Refresh file explorer
            except Exception as e:
                self.after(0, lambda: self._log(f"\nERROR: {str(e)}"))
            finally:
                self.after(0, lambda: self._set_ui_state("normal"))

        threading.Thread(target=_task, daemon=True).start()

    def _fix_current_file(self):
        current_file = self.file_manager.get_current_file()
        if not current_file:
            messagebox.showwarning("Error", "No file is currently open.")
            return

        self._set_ui_state("disabled")
        self.output_text.delete("1.0", tk.END)

        def _task():
            try:
                def progress_cb(msg):
                    self.after(0, self._log, msg)
                
                self.patch_manager.backup_file(current_file)
                fixed_code = self.qwen_engine.fix_code(current_file, progress_callback=progress_cb)
                
                if fixed_code:
                    self.patch_manager.apply_patch(current_file, fixed_code)
                    self.after(0, self._notify_parent_reload)
                    self.after(0, lambda: self._log("\nSUCCESS: Code fixed."))
                else:
                    self.after(0, lambda: self._log("\nFAILED to fix code."))
            except Exception as e:
                self.after(0, lambda: self._log(f"\nERROR: {str(e)}"))
            finally:
                self.after(0, lambda: self._set_ui_state("normal"))

        threading.Thread(target=_task, daemon=True).start()

    def _undo_edit(self):
        restored_file = self.patch_manager.undo_last_edit()
        if restored_file:
            self._log(f"Undid last edit. Restored {restored_file}.")
            self._notify_parent_reload()
        else:
            self._log("Nothing to undo or undo failed.")

    def _preview_project(self):
        workspace = self.get_workspace_root()
        if workspace:
            try:
                WebPreview.open_preview(workspace)
                self._log("Opened preview in browser.")
            except Exception as e:
                self._log(f"Preview failed: {str(e)}")

    def _notify_parent_reload(self):
        """Force the parent to reload the currently open file if it changed."""
        current_file = self.file_manager.get_current_file()
        if current_file and hasattr(self.parent, 'reload_file_if_open'):
            self.parent.reload_file_if_open(current_file)
