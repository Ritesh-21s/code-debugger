import customtkinter as ctk
from .command_parser import CommandParser
from .ai_command_helper import AICommandHelper
from .path_helper import PathHelper
from .file_actions import FileActions
import threading

class CommandConsole(ctk.CTkToplevel):
    def __init__(self, master, file_manager, ai_client, editor_callbacks, get_workspace_root_callback):
        super().__init__(master)
        
        self.title("Smart Command Console")
        self.geometry("640x120")
        self.attributes("-topmost", True)
        self.resizable(False, False)
        
        # Center on parent
        self.transient(master)
        
        self.parser = CommandParser()
        self.ai_helper = AICommandHelper(ai_client)
        self.path_helper = PathHelper(get_workspace_root_callback)
        self.file_actions = FileActions(file_manager, self.path_helper, editor_callbacks)
        
        # CodeEditor is injected after construction via set_code_editor()
        self.code_editor = None
        
        self.history = []
        self.history_index = -1

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.hide)
        self.bind("<Escape>", lambda e: self.hide())
        
        # Focus on entry
        self.after(100, self.input_entry.focus_set)

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        
        # Input Frame
        input_frame = ctk.CTkFrame(self, fg_color="transparent")
        input_frame.grid(row=0, column=0, padx=10, pady=(15, 5), sticky="ew")
        input_frame.grid_columnconfigure(0, weight=1)

        self.input_entry = ctk.CTkEntry(
            input_frame,
            placeholder_text="Type command... (e.g. 'change bg color in calculator.py')",
            height=35
        )
        self.input_entry.grid(row=0, column=0, sticky="ew")
        self.input_entry.bind("<Return>", lambda e: self.execute_command())
        self.input_entry.bind("<Up>", self._history_up)
        self.input_entry.bind("<Down>", self._history_down)

        # Buttons Frame
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=1, column=0, padx=10, pady=5, sticky="ew")
        
        ctk.CTkButton(btn_frame, text="Execute", width=80, command=self.execute_command,
                      fg_color="#2EA043", hover_color="#238636").pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Clear", width=80, command=self.clear_input).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Cancel", width=80, command=self.hide,
                      fg_color="transparent", border_width=1,
                      text_color=("gray10", "gray90")).pack(side="right", padx=5)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_code_editor(self, code_editor):
        """Inject the CodeEditor instance (called from MainWindow)."""
        self.code_editor = code_editor

    def execute_command(self):
        cmd_text = self.input_entry.get().strip()
        if not cmd_text:
            return
            
        self.input_entry.delete(0, ctk.END)
        self.history.append(cmd_text)
        self.history_index = len(self.history)
        
        print_cb = self.file_actions.editor_callbacks.get("print_output")
        if print_cb:
            print_cb(f"▶ {cmd_text}")

        def _process():
            # ── Step 1: Rule-based parser (fast, offline) ─────────────────────
            parsed_cmd = self.parser.parse(cmd_text)
            if parsed_cmd:
                self.after(0, self.file_actions.execute, parsed_cmd)
                return

            # ── Step 2: AI intent classification ──────────────────────────────
            if print_cb:
                self.after(0, print_cb, "🤖 Classifying intent via AI...")
                
            parsed_cmd = self.ai_helper.parse_command(cmd_text)

            if not parsed_cmd or parsed_cmd.get("action") == "unknown":
                if print_cb:
                    self.after(0, print_cb,
                               "❓ I couldn't understand that command. Please try rephrasing.")
                return

            # ── Step 3: Code editing intent → CodeEditor ───────────────────────
            if parsed_cmd.get("action") == "edit_code":
                if not self.code_editor:
                    if print_cb:
                        self.after(0, print_cb, "❌ Code editor is not available.")
                    return

                edit_prompt  = parsed_cmd.get("prompt") or cmd_text
                target_file  = parsed_cmd.get("target_file")

                # Normalise null / none strings the AI occasionally returns
                if isinstance(target_file, str) and target_file.lower() in ("null", "none", ""):
                    target_file = None

                workspace_root = self.path_helper.get_workspace_root_callback()

                def _edit_task():
                    self.code_editor.edit(edit_prompt, workspace_root, target_file)

                threading.Thread(target=_edit_task, daemon=True).start()
                return

            # ── Step 4: File-management action returned by AI ─────────────────
            self.after(0, self.file_actions.execute, parsed_cmd)

        threading.Thread(target=_process, daemon=True).start()

    def clear_input(self):
        self.input_entry.delete(0, ctk.END)

    def hide(self):
        self.withdraw()
        
    def show(self):
        self.deiconify()
        self.input_entry.focus_set()

    def _history_up(self, event):
        if self.history and self.history_index > 0:
            self.history_index -= 1
            self.input_entry.delete(0, ctk.END)
            self.input_entry.insert(0, self.history[self.history_index])

    def _history_down(self, event):
        if self.history and self.history_index < len(self.history) - 1:
            self.history_index += 1
            self.input_entry.delete(0, ctk.END)
            self.input_entry.insert(0, self.history[self.history_index])
        elif self.history_index == len(self.history) - 1:
            self.history_index += 1
            self.input_entry.delete(0, ctk.END)
