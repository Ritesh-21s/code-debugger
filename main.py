import customtkinter as ctk
import os
import sys

# Append the current config so modules work directly
sys.path.append(os.path.dirname(__file__))

from ui.main_window import MainWindow
from config.settings_manager import config

def main():
    # Load and setup initial config
    theme = config.get("theme")
    ctk.set_appearance_mode(theme)
    ctk.set_default_color_theme("blue")

    app = MainWindow()
    app.mainloop()

if __name__ == "__main__":
    main()
