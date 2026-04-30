import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import sys
import os
import threading

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from ui.file_explorer import FileExplorer
from ui.bottom_panel import BottomPanel
from ui.settings_window import SettingsWindow
from config.settings_manager import config
from utils.formatter_engine import format_code
from editor.text_editor import TextEditor
from ai.ai_client import AIClient
from ai.smart_tools import SmartTools
from runner.code_runner import CodeRunner
from files.file_manager import FileManager
from console.command_console import CommandConsole
from console.code_editor import CodeEditor
from ui.project_builder import ProjectBuilderWindow
from ui.ai_code_panel import AICodePanel
from ui.qa_tab import QATab

class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AI CodePad")
        self.geometry("1200x800")

        # Core functionality
        self.ai_client = AIClient()
        self.smart_tools = SmartTools()
        self.runner = CodeRunner()
        self.file_manager = FileManager()

        # Grid config
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self._build_toolbar()
        
        # Sidebar (File Explorer)
        self.sidebar = FileExplorer(self, on_file_select=self.open_file, width=250)
        self.sidebar.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)

        # Main Tabview
        self.main_tabview = ctk.CTkTabview(self)
        self.main_tabview.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)
        
        self.main_tabview.add("Code Editor")
        self.main_tabview.add("Q/A Assistant")

        # Code Editor Tab - PanedWindow
        self.paned_window = tk.PanedWindow(self.main_tabview.tab("Code Editor"), orient="vertical", bd=0, sashwidth=4, bg="#2b2b2b")
        self.paned_window.pack(fill="both", expand=True)

        # Editor
        self.editor = TextEditor(self.paned_window, ai_client=self.ai_client)
        self.paned_window.add(self.editor, minsize=400)

        # Bottom Panel
        self.bottom_panel = BottomPanel(self.paned_window, height=200)
        self.paned_window.add(self.bottom_panel, minsize=100)
        
        # Q/A Assistant Tab
        self.qa_tab = QATab(self.main_tabview.tab("Q/A Assistant"), ai_client=self.ai_client, get_workspace_root_callback=self.get_workspace_root)
        self.qa_tab.pack(fill="both", expand=True)

        # Shortcuts
        self.bind("<Control-s>", lambda e: self.save_file())
        self.bind("<Control-r>", lambda e: self.run_code())
        self.bind("<Control-k>", lambda e: self.open_command_console())

        # Command Console & AI Panel
        self.command_console = None
        self.ai_code_panel = None

        # Auto-save loop (every 5 minutes)
        self.auto_save_interval = 5 * 60 * 1000 # 5 minutes in ms
        self.after(self.auto_save_interval, self.auto_save_loop)

    def _build_toolbar(self):
        self.toolbar = ctk.CTkFrame(self)
        self.toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=5, pady=5)

        self.toolbar_top = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        self.toolbar_top.pack(fill="x", padx=2, pady=2)
        
        self.toolbar_bottom = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        self.toolbar_bottom.pack(fill="x", padx=2, pady=2)

        # Top Toolbar controls
        ctk.CTkButton(self.toolbar_top, text="New File", width=70, command=self.new_file).pack(side="left", padx=2)
        ctk.CTkButton(self.toolbar_top, text="Open File", width=70, command=self.open_file_dialog).pack(side="left", padx=2)
        ctk.CTkButton(self.toolbar_top, text="Open Folder", width=80, command=self.open_folder_dialog).pack(side="left", padx=2)
        ctk.CTkButton(self.toolbar_top, text="Save", width=70, command=self.save_file).pack(side="left", padx=2)
        
        ctk.CTkButton(self.toolbar_top, text="Format Code", width=100, command=self.format_current_file, fg_color="#3b82f6", hover_color="#2563eb").pack(side="left", padx=2)
        
        # Spacer
        ctk.CTkLabel(self.toolbar_top, text=" | ").pack(side="left")
        
        ctk.CTkButton(self.toolbar_top, text="▶ Run Code (Ctrl+R)", width=120, fg_color="#2EA043", hover_color="#238636", command=self.run_code).pack(side="left", padx=2)

        # Settings, AI Panel & Console (Top Right)
        ctk.CTkButton(self.toolbar_top, text="⚙ Settings", width=80, command=self.open_settings).pack(side="right", padx=5)
        ctk.CTkButton(self.toolbar_top, text="💬 Console (Ctrl+K)", width=120, command=self.open_command_console, fg_color="#6366f1", hover_color="#4f46e5").pack(side="right", padx=5)
        ctk.CTkButton(self.toolbar_top, text="✨ AI Code Editing", width=130, command=self.open_ai_code_panel, fg_color="#db2777", hover_color="#be185d").pack(side="right", padx=5)

        # Bottom Toolbar AI Tools
        ctk.CTkLabel(self.toolbar_bottom, text="AI Tools:").pack(side="left", padx=5)
        ctk.CTkButton(self.toolbar_bottom, text="Project Builder", width=100, command=self.open_project_builder, fg_color="#8b5cf6", hover_color="#7c3aed").pack(side="left", padx=2)
        ctk.CTkButton(self.toolbar_bottom, text="Generate Code", width=100, command=self.prompt_generate_code).pack(side="left", padx=2)
        ctk.CTkButton(self.toolbar_bottom, text="Fix Code", width=80, command=self.ai_fix_code).pack(side="left", padx=2)
        ctk.CTkButton(self.toolbar_bottom, text="Explain Errs", width=90, command=self.ai_explain_error).pack(side="left", padx=2)
        ctk.CTkButton(self.toolbar_bottom, text="Find Logic Bugs", width=110, command=self.ai_find_logic_bugs).pack(side="left", padx=2)
        ctk.CTkButton(self.toolbar_bottom, text="Add Comments", width=100, command=self.ai_add_comments).pack(side="left", padx=2)

    def reload_file_if_open(self, filepath):
        """
        Called by CodeEditor after saving a file.
        If the file is currently open in the editor, reload it so the user sees the changes.
        """
        current = self.file_manager.get_current_file()
        if current and os.path.normpath(current) == os.path.normpath(filepath):
            try:
                content = self.file_manager.open_file(filepath)
                self.after(0, self.editor.set_content, content, filepath)
                self.after(0, self.bottom_panel.append_output,
                           f"🔄 Editor reloaded: {os.path.basename(filepath)}")
            except Exception:
                pass

    def open_command_console(self):
        if not self.command_console:
            editor_cb = {
                "open_file": self.open_file,
                "save_current_file": self.save_file_as,
                "get_current_file_content": self.editor.get_content,
                "print_output": self.bottom_panel.append_output
            }
            def _get_workspace_root_for_console():
                return self.get_workspace_root()

            self.command_console = CommandConsole(
                self,
                self.file_manager,
                self.ai_client,
                editor_cb,
                _get_workspace_root_for_console
            )

            # Inject the CodeEditor so the console can handle code-edit prompts
            code_editor = CodeEditor(
                ai_client=self.ai_client,
                print_callback=self.bottom_panel.append_output,
                reload_callback=self.reload_file_if_open
            )
            self.command_console.set_code_editor(code_editor)

        self.command_console.show()

    def get_workspace_root(self):
        # Helper to get the current workspace root
        if hasattr(self.sidebar, 'workspace_path') and self.sidebar.workspace_path:
            return self.sidebar.workspace_path
        if self.file_manager.get_current_file():
            return os.path.dirname(self.file_manager.get_current_file())
        return os.getcwd()

    def open_ai_code_panel(self):
        if self.ai_code_panel is None or not self.ai_code_panel.winfo_exists():
            self.ai_code_panel = AICodePanel(
                self,
                self.ai_client,
                self.file_manager,
                self.get_workspace_root
            )
        else:
            self.ai_code_panel.focus()

    def save_file_as(self, path=None):
        if path:
            content = self.editor.get_content()
            
            # Auto format if enabled
            if config.get("auto_format_on_save"):
                try:
                    content = format_code(content, path)
                    # Update editor with formatted code
                    self.editor.set_content(content, path)
                except Exception as e:
                    print(f"Auto-format failed: {e}")
                    
            self.file_manager.save_file(content, path)
            self.editor.filename = path
            self.editor._highlight_syntax()
            self.bottom_panel.append_output(f"File saved successfully to {path}.")
            # Also update file explorer if necessary
        else:
            self.save_file()

    def auto_save_loop(self):
        # Auto-save only if file exists
        if self.file_manager.get_current_file():
            try:
                content = self.editor.get_content()
                self.file_manager.save_file(content, self.file_manager.get_current_file())
                self.bottom_panel.append_output("Auto-saved current file.")
            except Exception:
                pass
        self.after(self.auto_save_interval, self.auto_save_loop)

    def new_file(self):
        self.file_manager.set_current_file(None)
        self.editor.set_content("", "untitled.py")

    def open_file_dialog(self):
        filepath = filedialog.askopenfilename(filetypes=[("All Files", "*.*")])
        if filepath:
            self.open_file(filepath)

    def open_folder_dialog(self):
        folderpath = filedialog.askdirectory()
        if folderpath:
            os.chdir(folderpath)
            self.sidebar.workspace_path = folderpath
            self.sidebar.populate_tree()
            self.bottom_panel.append_output(f"Opened folder: {folderpath}")

    def open_file(self, filepath):
        try:
            content = self.file_manager.open_file(filepath)
            self.editor.set_content(content, filepath)
            self.bottom_panel.clear()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open file:\n{e}")

    def save_file(self):
        content = self.editor.get_content()
        filepath = self.file_manager.get_current_file()
        if not filepath:
            filepath = filedialog.asksaveasfilename(defaultextension=".py", filetypes=[("All Files", "*.*")])
            if not filepath:
                return

        try:
            # Auto format if enabled
            if config.get("auto_format_on_save"):
                try:
                    content = format_code(content, filepath)
                    # Update editor with formatted code
                    self.editor.set_content(content, filepath)
                except Exception as e:
                    print(f"Auto-format failed: {e}")
                    
            self.file_manager.save_file(content, filepath)
            self.editor.filename = filepath
            # Re-highlight syntax logic to catch file extension changes
            self.editor._highlight_syntax()
            self.bottom_panel.append_output("File saved successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save file:\n{e}")

    def format_current_file(self):
        filepath = self.file_manager.get_current_file()
        if not filepath:
            messagebox.showwarning("Warning", "Please save the file first to detect its language.")
            return
            
        content = self.editor.get_content()
        self.bottom_panel.set_output(f"Formatting {os.path.basename(filepath)}...")
        
        try:
            formatted = format_code(content, filepath)
            self.editor.set_content(formatted, filepath)
            self.bottom_panel.append_output("Code beautified and formatted successfully.")
        except Exception as e:
            self.bottom_panel.append_output(f"Formatting failed: {e}")

    def run_code(self):
        self.save_file() # Ensure latest code is saved
        filepath = self.file_manager.get_current_file()
        
        if not filepath:
            return

        self.bottom_panel.set_output("Running...")
        self.bottom_panel.set_explanation("")
        
        # Provide async runner
        def _run():
            out, err = self.runner.run_code(filepath)
            
            # Switch back to UI thread safely
            self.after(0, self._on_run_completed, out, err)
            
        t = threading.Thread(target=_run)
        t.daemon = True
        t.start()

    def _on_run_completed(self, out, err):
        self.bottom_panel.set_output(out + "\n\n" + ("=== STDERR ===\n" + err if err else ""))
        
        if err:
            self.last_err = err
            # automatically call explain error
            self.ai_explain_error()

    def _get_current_language(self):
        ext = os.path.splitext(self.editor.filename)[1] if self.editor.filename else ".py"
        lang_map = {
            '.py': 'python', 
            '.js': 'javascript', 
            '.ts': 'typescript',
            '.html': 'html', 
            '.css': 'css',
            '.java': 'java', 
            '.cpp': 'c++',
            '.c': 'c',
            '.json': 'json'
        }
        return lang_map.get(ext.lower(), "python")

    def prompt_generate_code(self):
        prompt = ctk.CTkInputDialog(text="Enter prompt carefully, e.g., 'Create calculator in Python':", title="AI Generate Code").get_input()
        if not prompt: return
        
        self.bottom_panel.set_explanation("AI is generating code...")
        
        def _task():
            lang = self._get_current_language()
            code = self.smart_tools.generate_code_from_prompt(prompt, language=lang)
            self.after(0, self.editor.insert_text, code)
            self.after(0, self.bottom_panel.set_explanation, "Code Generated successfully.")
        
        t = threading.Thread(target=_task)
        t.start()

    def ai_fix_code(self):
        code = self.editor.get_content()
        err = getattr(self, 'last_err', "No errors found from last run")
        lang = self._get_current_language()
        
        self.bottom_panel.set_explanation(f"AI is fixing the {lang} code...")
        def _task():
            fixed = self.smart_tools.fix_code(code, err, language=lang)
            self.after(0, self.editor.set_content, fixed, self.editor.filename)
            self.after(0, self.bottom_panel.set_explanation, "Fix Attempted.")
        t = threading.Thread(target=_task)
        t.start()

    def ai_explain_error(self):
        err = getattr(self, 'last_err', None)
        if not err:
            self.bottom_panel.set_explanation("Run the code first to catch errors.")
            return

        self.bottom_panel.set_explanation("AI is analyzing the error...")
        code = self.editor.get_content()
        
        def _task():
            exp = self.smart_tools.explain_error(err, code)
            self.after(0, self.bottom_panel.set_explanation, exp)
        t = threading.Thread(target=_task)
        t.start()

    def ai_find_logic_bugs(self):
        code = self.editor.get_content()
        lang = self._get_current_language()
        self.bottom_panel.set_explanation(f"Detecting logic bugs in {lang}...")
        def _task():
            bugs = self.smart_tools.detect_logical_errors(code, language=lang)
            self.after(0, self.bottom_panel.set_explanation, bugs)
        t = threading.Thread(target=_task)
        t.start()
        
    def ai_add_comments(self):
        code = self.editor.get_content()
        lang = self._get_current_language()
        self.bottom_panel.set_explanation(f"Adding comments to {lang}...")
        def _task():
            commented = self.smart_tools.add_comments(code, language=lang)
            self.after(0, self.editor.set_content, commented, self.editor.filename)
            self.after(0, self.bottom_panel.set_explanation, "Comments Added.")
        t = threading.Thread(target=_task)
        t.start()

    def open_project_builder(self):
        ProjectBuilderWindow(self, self.ai_client, self.file_manager)

    def open_settings(self):
        SettingsWindow(self)
