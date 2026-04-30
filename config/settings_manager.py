import os
import json

CONFIG_FILE = "settings.json"

DEFAULT_SETTINGS = {
    "api_key": "",
    "theme": "Dark",
    "font_size": 14,
    "auto_save": False,
    "suggestion_speed": 1000, # ms delay before suggesting
    "typing_animation": True,
    "auto_format_on_save": True
}

class SettingsManager:
    def __init__(self):
        self.settings = DEFAULT_SETTINGS.copy()
        self.load()

    def load(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    data = json.load(f)
                    self.settings.update(data)
            except Exception as e:
                print("Failed to load settings:", e)
        else:
            self.save()

    def save(self):
        try:
            with open(CONFIG_FILE, "w") as f:
                json.dump(self.settings, f, indent=4)
        except Exception as e:
            print("Failed to save settings:", e)

    def get(self, key):
        return self.settings.get(key, DEFAULT_SETTINGS.get(key))

    def set(self, key, value):
        self.settings[key] = value
        self.save()

# Global settings instance
config = SettingsManager()
