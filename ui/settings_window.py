import customtkinter as ctk
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config.settings_manager import config

class SettingsWindow(ctk.CTkToplevel):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.title("Settings")
        self.geometry("400x300")
        
        # Make it a modal dialog
        if self.master:
            self.transient(self.master)
        self.grab_set()
        self.focus_force()
        
        self.grid_columnconfigure(1, weight=1)
        
        # API Key
        self.api_label = ctk.CTkLabel(self, text="Groq API Key:")
        self.api_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        
        self.api_entry = ctk.CTkEntry(self, show="*", width=200)
        self.api_entry.grid(row=0, column=1, padx=20, pady=(20, 10), sticky="ew")
        self.api_entry.insert(0, config.get("api_key") or "")
        
        # Theme Choice
        self.theme_label = ctk.CTkLabel(self, text="Theme:")
        self.theme_label.grid(row=1, column=0, padx=20, pady=10, sticky="w")
        
        self.theme_combo = ctk.CTkComboBox(self, values=["Dark", "Light", "System"])
        self.theme_combo.grid(row=1, column=1, padx=20, pady=10, sticky="ew")
        self.theme_combo.set(config.get("theme"))

        # AI Suggestion Speed
        self.speed_label = ctk.CTkLabel(self, text="Suggestion Delay (ms):")
        self.speed_label.grid(row=2, column=0, padx=20, pady=10, sticky="w")
        
        self.speed_entry = ctk.CTkEntry(self, width=100)
        self.speed_entry.grid(row=2, column=1, padx=20, pady=10, sticky="w")
        self.speed_entry.insert(0, str(config.get("suggestion_speed")))

        # Auto Format on Save
        self.format_label = ctk.CTkLabel(self, text="Auto Format on Save:")
        self.format_label.grid(row=3, column=0, padx=20, pady=10, sticky="w")
        
        self.format_var = ctk.BooleanVar(value=config.get("auto_format_on_save"))
        self.format_switch = ctk.CTkSwitch(self, text="", variable=self.format_var)
        self.format_switch.grid(row=3, column=1, padx=20, pady=10, sticky="w")

        # Save Button
        self.save_btn = ctk.CTkButton(self, text="Save Settings", command=self.save_settings)
        self.save_btn.grid(row=4, column=0, columnspan=2, pady=20)
        
    def save_settings(self):
        config.set("api_key", self.api_entry.get().strip())
        config.set("theme", self.theme_combo.get())
        config.set("auto_format_on_save", self.format_var.get())
        try:
            config.set("suggestion_speed", int(self.speed_entry.get().strip()))
        except ValueError:
            pass # keep old value
            
        ctk.set_appearance_mode(config.get("theme"))
        self.destroy()
