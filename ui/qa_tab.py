import customtkinter as ctk
import tkinter as tk
import threading
from tkinter import messagebox
from ai.workspace_scanner import WorkspaceScanner
from ai.qa_assistant import QAAssistant
from ai.error_analyzer import ErrorAnalyzer
from runner.terminal_engine import TerminalEngine

class QATab(ctk.CTkFrame):
    def __init__(self, master, ai_client, get_workspace_root_callback, **kwargs):
        super().__init__(master, **kwargs)

        self.get_workspace_root = get_workspace_root_callback
        
        # Core AI & Logic Components
        self.scanner = WorkspaceScanner()
        self.assistant = QAAssistant(ai_client)
        self.error_analyzer = ErrorAnalyzer(ai_client)
        self.terminal = TerminalEngine(
            output_callback=self._on_terminal_output,
            error_callback=self._on_terminal_error,
            exit_callback=self._on_terminal_exit
        )

        self._build_ui()

    def _build_ui(self):
        # Use PanedWindow to split Chat (Left) and Terminal (Right)
        self.paned_window = tk.PanedWindow(self, orient="horizontal", bd=0, sashwidth=4, bg="#2b2b2b")
        self.paned_window.pack(fill="both", expand=True, padx=5, pady=5)

        # ---------------------------------------------
        # Left Section: AI Chat Area
        # ---------------------------------------------
        self.chat_frame = ctk.CTkFrame(self.paned_window)
        self.paned_window.add(self.chat_frame, minsize=300)

        # Chat History
        self.chat_history = ctk.CTkTextbox(self.chat_frame, state="disabled", wrap="word", font=("Segoe UI", 13))
        self.chat_history.pack(fill="both", expand=True, padx=5, pady=(5, 0))
        self.chat_history.tag_config("user", foreground="#60A5FA")
        self.chat_history.tag_config("ai", foreground="#D1D5DB")
        self.chat_history.tag_config("system", foreground="#9CA3AF")

        # Input Area
        self.chat_input_frame = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        self.chat_input_frame.pack(fill="x", padx=5, pady=5)

        self.chat_entry = ctk.CTkEntry(self.chat_input_frame, placeholder_text="Ask AI (e.g., 'install flask', 'why is it failing?')...")
        self.chat_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.chat_entry.bind("<Return>", lambda e: self.ask_ai())

        self.ask_btn = ctk.CTkButton(self.chat_input_frame, text="Ask AI", width=80, command=self.ask_ai)
        self.ask_btn.pack(side="right")

        # ---------------------------------------------
        # Right Section: Embedded Terminal Area
        # ---------------------------------------------
        self.term_frame = ctk.CTkFrame(self.paned_window)
        self.paned_window.add(self.term_frame, minsize=400)

        # Terminal Output
        self.term_output = ctk.CTkTextbox(self.term_frame, state="disabled", wrap="word", 
                                          font=("Consolas", 13), fg_color="#1E1E1E", text_color="#D4D4D4")
        self.term_output.pack(fill="both", expand=True, padx=5, pady=(5, 0))

        # Terminal Input Area (Manual & Suggested Commands)
        self.term_input_frame = ctk.CTkFrame(self.term_frame, fg_color="transparent")
        self.term_input_frame.pack(fill="x", padx=5, pady=5)

        self.term_entry = ctk.CTkEntry(self.term_input_frame, placeholder_text="Suggested command will appear here...", font=("Consolas", 13))
        self.term_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.term_entry.bind("<Return>", lambda e: self._handle_term_enter())

        self.run_btn = ctk.CTkButton(self.term_input_frame, text="Run", width=60, fg_color="#2EA043", hover_color="#238636", command=self.run_command)
        self.run_btn.pack(side="left", padx=2)

        # Terminal Tools Toolbar
        self.term_tools_frame = ctk.CTkFrame(self.term_frame, fg_color="transparent")
        self.term_tools_frame.pack(fill="x", padx=5, pady=(0, 5))

        ctk.CTkButton(self.term_tools_frame, text="Stop Process", width=100, fg_color="#EF4444", hover_color="#DC2626", command=self.terminal.stop_process).pack(side="left", padx=2)
        ctk.CTkButton(self.term_tools_frame, text="Clear Terminal", width=110, command=self.clear_terminal).pack(side="left", padx=2)
        ctk.CTkButton(self.term_tools_frame, text="Scan Project", width=100, command=self.manual_scan).pack(side="right", padx=2)

        self._append_chat("System", "Q/A Assistant ready. Ask me to run projects, install dependencies, or fix errors.", "system")

    # ---------------------------------------------
    # AI Chat Logic
    # ---------------------------------------------
    def _append_chat(self, sender, text, tag="ai"):
        self.chat_history.configure(state="normal")
        self.chat_history.insert("end", f"{sender}:\n", tag)
        self.chat_history.insert("end", f"{text}\n\n", "ai" if tag == "system" else tag)
        self.chat_history.see("end")
        self.chat_history.configure(state="disabled")

    def ask_ai(self):
        query = self.chat_entry.get().strip()
        if not query:
            return

        self.chat_entry.delete(0, "end")
        self._append_chat("You", query, "user")
        self.ask_btn.configure(state="disabled", text="Thinking...")

        def _task():
            workspace_root = self.get_workspace_root()
            context = self.scanner.scan(workspace_root)
            
            response_data = self.assistant.ask(query, context)
            self.after(0, self._handle_ai_response, response_data)

        threading.Thread(target=_task, daemon=True).start()

    def _handle_ai_response(self, data):
        self.ask_btn.configure(state="normal", text="Ask AI")
        
        explanation = data.get("response", "No explanation provided.")
        command = data.get("command", "")
        is_dangerous = data.get("is_dangerous", False)

        self._append_chat("AI Assistant", explanation, "ai")

        if command:
            self._append_chat("System", f"Command suggested: {command}", "system")
            # Populate terminal entry but don't run automatically
            self.term_entry.delete(0, "end")
            self.term_entry.insert(0, command)
            
            if is_dangerous:
                self._append_chat("System", "⚠️ WARNING: This command is flagged as dangerous. Please review carefully before running.", "system")

    # ---------------------------------------------
    # Terminal & Error Logic
    # ---------------------------------------------
    def _on_terminal_output(self, text):
        self.term_output.configure(state="normal")
        self.term_output.insert("end", text)
        self.term_output.see("end")
        self.term_output.configure(state="disabled")

    def _on_terminal_error(self, error_text, exit_code):
        self._append_chat("System", f"Process exited with code {exit_code}. Analyzing error...", "system")
        
        def _analyze():
            workspace_root = self.get_workspace_root()
            context = self.scanner.scan(workspace_root)
            fix_data = self.error_analyzer.analyze(error_text, context)
            self.after(0, self._handle_fix_suggestion, fix_data)
            
        threading.Thread(target=_analyze, daemon=True).start()

    def _handle_fix_suggestion(self, fix_data):
        explanation = fix_data.get("explanation", "Could not analyze the error.")
        command = fix_data.get("command", "")
        
        self._append_chat("AI Fixer", f"Detected Error:\n{explanation}", "ai")
        if command:
            self._append_chat("System", f"Suggested Fix Command: {command}", "system")
            self.term_entry.delete(0, "end")
            self.term_entry.insert(0, command)

    def _on_terminal_exit(self, return_code):
        self._on_terminal_output(f"\n[Process exited with code {return_code}]\n")

    def run_command(self):
        command = self.term_entry.get().strip()
        if not command:
            return

        # Simple manual danger check as fallback
        dangerous_keywords = ["rm -rf", "del /f", "format", "shutdown"]
        if any(kw in command.lower() for kw in dangerous_keywords):
            if not messagebox.askyesno("Dangerous Command", f"Are you sure you want to run this potentially dangerous command?\n\n{command}"):
                return

        # Clear entry and run
        self.term_entry.delete(0, "end")
        self._on_terminal_output(f"\n$ {command}\n")
        
        cwd = self.get_workspace_root()
        self.terminal.run_command(command, cwd=cwd)

    def _handle_term_enter(self):
        """Handle Enter key in terminal entry. Either run command or send stdin if running."""
        text = self.term_entry.get().strip()
        if not text:
            return
            
        if self.terminal.is_running:
            self.term_entry.delete(0, "end")
            self.terminal.send_input(text)
        else:
            self.run_command()

    def clear_terminal(self):
        self.term_output.configure(state="normal")
        self.term_output.delete("1.0", "end")
        self.term_output.configure(state="disabled")

    def manual_scan(self):
        cwd = self.get_workspace_root()
        res = self.scanner.scan(cwd)
        self._append_chat("System", f"Scanned Workspace ({cwd}):\n{res}", "system")
