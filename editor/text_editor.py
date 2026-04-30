import tkinter as tk
import customtkinter as ctk
from pygments import lex
from pygments.lexers import get_lexer_for_filename
from pygments.styles import get_style_by_name
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from utils.theme import get_text_theme, COLORS

class LineNumbers(tk.Canvas):
    def __init__(self, *args, **kwargs):
        tk.Canvas.__init__(self, *args, **kwargs)
        self.textwidget = None

    def attach(self, text_widget):
        self.textwidget = text_widget

    def redraw(self, *args):
        self.delete("all")
        if not self.textwidget:
            return

        i = self.textwidget.index("@0,0")
        while True :
            dline = self.textwidget.dlineinfo(i)
            if dline is None: break
            y = dline[1]
            linenum = str(i).split(".")[0]
            self.create_text(2, y, anchor="nw", text=linenum, font=self.textwidget.cget("font"), fill=COLORS["line_number_fg"])
            i = self.textwidget.index("%s+1line" % i)

class TextEditor(ctk.CTkFrame):
    def __init__(self, master, ai_client=None, **kwargs):
        super().__init__(master, **kwargs)

        self.ai_client = ai_client
        self.font = ("Consolas", 14)
        
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.linenumbers = LineNumbers(self, width=40, bg=COLORS["line_number_bg"], highlightthickness=0)
        self.linenumbers.grid(row=0, column=0, sticky="ns")

        theme = get_text_theme()
        
        self.text = tk.Text(self, font=self.font, bg=theme["bg"], fg=theme["fg"], 
                            insertbackground=theme["insertbackground"], selectbackground=theme["selectbackground"],
                            undo=True, wrap="none", borderwidth=0, highlightthickness=0)
        self.text.grid(row=0, column=1, sticky="nsew")

        # Scrollbars
        self.v_scroll = ctk.CTkScrollbar(self, orientation="vertical", command=self.text.yview)
        self.v_scroll.grid(row=0, column=2, sticky="ns")
        self.text.configure(yscrollcommand=self.v_scroll.set)
        
        self.h_scroll = ctk.CTkScrollbar(self, orientation="horizontal", command=self.text.xview)
        self.h_scroll.grid(row=1, column=1, sticky="ew")
        self.text.configure(xscrollcommand=self.h_scroll.set)

        self.linenumbers.attach(self.text)
        
        # Tags for syntax highlighting
        self.style = get_style_by_name("monokai")
        self._setup_tags()

        # Ghost text tag
        self.text.tag_configure("Ghost", foreground=COLORS["ghost_text"], font=("Consolas", 14, "italic"))
        self.ghost_suggestion = ""
        self.ghost_showing = False

        # Suggestion pause state — set to True after ESC, cleared on next normal keypress
        self.suggestions_paused = False

        # Event bindings
        self.text.bind("<<Modified>>", self._on_change)
        self.text.bind("<Configure>", self._on_change)
        self.text.bind("<KeyRelease>", self._on_key_release)
        self.text.bind("<Tab>", self._on_tab)
        self.text.bind("<Right>", self._on_right_arrow)
        self.text.bind("<Return>", self._auto_indent)
        # ESC must be caught on KeyPress so we can cancel any pending timer
        # before it fires in the same event loop cycle.
        self.text.bind("<KeyPress-Escape>", self._on_escape)

        self.filename = "untitled.py"
        self._typing_timer = None
        self._highlight_timer = None

    def _setup_tags(self):
        for token, style in self.style:
            color = style['color']
            if color:
                self.text.tag_configure(str(token), foreground="#" + color)
            # You can add italic/bold here if pygments style dict specifies it

    def _on_change(self, event=None):
        self.linenumbers.redraw()
        if self._highlight_timer:
            self.after_cancel(self._highlight_timer)
        self._highlight_timer = self.after(500, self._highlight_syntax)
        self.text.edit_modified(False)

    def _highlight_syntax(self):
        if not self.filename:
            return
        try:
            lexer = get_lexer_for_filename(self.filename)
        except:
            return  # Lexer not found

        content = self.text.get("1.0", "end-1c")
        
        # We temporarily remove all tags
        for token, _ in self.style:
            self.text.tag_remove(str(token), "1.0", "end")
            
        self.text.mark_set("range_start", "1.0")
        
        for token, text_str in lex(content, lexer):
            if not text_str:
                continue
            lines = text_str.split("\n")
            for i, line in enumerate(lines):
                if line:
                    self.text.mark_set("range_end", f"range_start + {len(line)}c")
                    self.text.tag_add(str(token), "range_start", "range_end")
                    self.text.mark_set("range_start", "range_end")
                if i < len(lines) - 1:
                    # Newline character
                    self.text.mark_set("range_start", "range_start + 1c")

    def _auto_indent(self, event):
        """Auto indent on hitting enter based on previous line"""
        current_idx = self.text.index("insert")
        prev_line_idx = f"{current_idx.split('.')[0]}.0 - 1 line"
        prev_line_text = self.text.get(prev_line_idx, f"{prev_line_idx} lineend")
        
        indent = len(prev_line_text) - len(prev_line_text.lstrip(' \t'))
        
        if prev_line_text.strip().endswith(":"):
            indent += 4
            
        if indent > 0:
            self.text.insert("insert", " " * indent)
            
    # ------------------------------------------------------------------ #
    # Keys that do NOT constitute "real" typing — they are navigation,
    # modifier, or function keys that should never lift the ESC pause.
    # ------------------------------------------------------------------ #
    _NON_RESUME_KEYS = frozenset({
        "Escape", "Shift_L", "Shift_R", "Control_L", "Control_R",
        "Alt_L", "Alt_R", "Meta_L", "Meta_R", "Super_L", "Super_R",
        "Caps_Lock", "Num_Lock", "Scroll_Lock",
        "F1", "F2", "F3", "F4", "F5", "F6",
        "F7", "F8", "F9", "F10", "F11", "F12",
    })

    def _on_escape(self, event):
        """ESC: clear ghost, cancel any pending suggestion timer, enter pause mode."""
        # 1. Cancel the pending debounce timer so it cannot fire after ESC.
        if self._typing_timer:
            self.after_cancel(self._typing_timer)
            self._typing_timer = None

        # 2. Clear any visible ghost text.
        self.clear_ghost()

        # 3. Enter pause mode — suppresses all future suggestions until
        #    a normal key is pressed.
        self.suggestions_paused = True

        # Return "break" so ESC does NOT propagate and accidentally
        # close dialogs / windows.
        return "break"

    def _on_key_release(self, event):
        # ── Lift the ESC pause on any real keypress ──────────────────────
        if self.suggestions_paused and event.keysym not in self._NON_RESUME_KEYS:
            self.suggestions_paused = False
            # Do NOT schedule a suggestion on this very keypress —
            # the user just resumed; let them type one more character first.
            # We still fall through to clear stale ghost text below.

        # Clear ghost text if typing something else
        if self.ghost_showing:
            if event.keysym not in ("Tab", "Right", "Shift_L", "Shift_R", "Control_L", "Control_R", "Return"):
                self.clear_ghost()

        # Debounce the AI live suggestion — skip entirely while paused
        if self.ai_client and not self.suggestions_paused:
            if self._typing_timer:
                self.after_cancel(self._typing_timer)
            # Ignore navigation/modifier keys for triggering AI
            if event.keysym not in ("Up", "Down", "Left", "Right", "Shift_L", "Shift_R", "Control_L", "Alt_L", "Escape"):
                self.custom_speed = 1000  # configurable later via settings
                self._typing_timer = self.after(self.custom_speed, self._trigger_ai_suggestion)

    def _trigger_ai_suggestion(self):
        # Run in a separate thread so UI doesn't freeze
        import threading
        t = threading.Thread(target=self._fetch_suggestion)
        t.daemon = True
        t.start()

    def _fetch_suggestion(self):
        # Guard: if ESC was pressed while the thread was starting, abort.
        if self.suggestions_paused:
            return

        current_pos = self.text.index("insert")
        code_before = self.text.get("1.0", current_pos)
        code_after = self.text.get(current_pos, "end-1c")

        # Heuristic: only suggest if there is meaningful content
        if len(code_before.strip()) < 3:
            return

        ext = os.path.splitext(self.filename)[1] if self.filename else ".txt"
        lang_map = {'.py': 'python', '.js': 'javascript', '.html': 'html', '.java': 'java', '.cpp': 'cpp'}
        lang = lang_map.get(ext.lower(), "python")

        suggestion = self.ai_client.get_ghost_suggestion(code_before, code_after, lang)

        # Final guard: reject suggestion if user pressed ESC while the API call was in flight.
        if not self.suggestions_paused and not suggestion.startswith("Error"):
            self.after(0, self.show_ghost, suggestion)

    def show_ghost(self, text):
        self.clear_ghost()
        if not text:
            return
        
        # Ensure we just add it gently
        self.ghost_suggestion = text
        current_pos = self.text.index("insert")
        
        # Check if the text matches the first part to prevent duplication visual glitches
        # For simplicity, we just insert after cursor with Ghost tag
        self.text.insert(current_pos, text, "Ghost")
        
        # Move cursor back to original position
        self.text.mark_set("insert", current_pos)
        self.ghost_showing = True

    def clear_ghost(self):
        if self.ghost_showing:
            # We must be careful to delete only the Ghost text.
            # Easiest way: remove text that has the Ghost tag.
            ranges = self.text.tag_ranges("Ghost")
            if ranges:
                self.text.delete(ranges[0], ranges[1])
            self.ghost_showing = False
            self.ghost_suggestion = ""

    def _on_tab(self, event):
        if self.ghost_showing:
            # Accept suggestion
            self.accept_ghost()
            return "break" # Prevent default tab behavior
        
        # Default tab behavior: insert 4 spaces
        self.text.insert("insert", "    ")
        return "break"

    def _on_right_arrow(self, event):
        if self.ghost_showing:
            self.accept_ghost()
            return "break"
            
    def accept_ghost(self):
        # Instead of inserting afresh, we remove the Ghost tag and advance the cursor
        ranges = self.text.tag_ranges("Ghost")
        if ranges:
            self.text.tag_remove("Ghost", ranges[0], ranges[1])
            self.text.mark_set("insert", ranges[1])
        self.ghost_showing = False
        self.ghost_suggestion = ""
        self._highlight_syntax()

    def set_content(self, content, filename):
        self.filename = filename
        self.clear_ghost()
        self.text.delete("1.0", "end")
        self.text.insert("1.0", content)
        self._highlight_syntax()
        self.linenumbers.redraw()

    def get_content(self):
        self.clear_ghost()
        return self.text.get("1.0", "end-1c")

    def insert_text(self, text):
        self.clear_ghost()
        self.text.insert("insert", text)
        self._highlight_syntax()
