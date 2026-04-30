import customtkinter as ctk

class BottomPanel(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure((0, 1), weight=1)
        
        # Output Terminal Area
        self.output_label = ctk.CTkLabel(self, text="Terminal Output", font=("Inter", 12, "bold"))
        self.output_label.grid(row=0, column=0, padx=10, pady=(5, 0), sticky="w")
        
        self.output_text = ctk.CTkTextbox(self, fg_color="#1e1e1e", text_color="#d4d4d4", font=("Consolas", 12))
        self.output_text.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        
        # AI Explanation Area
        self.explanation_label = ctk.CTkLabel(self, text="AI Error Explanation", font=("Inter", 12, "bold"))
        self.explanation_label.grid(row=0, column=1, padx=10, pady=(5, 0), sticky="w")
        
        self.explanation_text = ctk.CTkTextbox(self, fg_color="#1e1e1e", text_color="#6a9955", font=("Inter", 12))
        self.explanation_text.grid(row=1, column=1, padx=10, pady=(0, 10), sticky="nsew")

    def append_output(self, text):
        self.output_text.insert("end", text + "\n")
        self.output_text.see("end")
        
    def set_output(self, text):
        self.output_text.delete("1.0", "end")
        if text:
            self.output_text.insert("end", text)
            
    def set_explanation(self, text):
        self.explanation_text.delete("1.0", "end")
        if text:
            self.explanation_text.insert("end", text)
            
    def clear(self):
        self.output_text.delete("1.0", "end")
        self.explanation_text.delete("1.0", "end")
