# Theme configurations for the standard Tkinter components that customtkinter doesn't style fully (like Text widget)
# We will use pygments for syntax highlighting in text_editor.py, but need base colors here.

COLORS = {
    "bg_dark": "#1e1e1e",
    "fg_dark": "#d4d4d4",
    "bg_light": "#ffffff",
    "fg_light": "#000000",
    "accent": "#007acc",
    "line_number_bg": "#252526",
    "line_number_fg": "#858585",
    "cursor": "#ffffff",
    "ghost_text": "#6a9955"
}

def get_text_theme():
    return {
        "bg": COLORS["bg_dark"],
        "fg": COLORS["fg_dark"],
        "insertbackground": COLORS["cursor"],
        "selectbackground": COLORS["accent"]
    }
