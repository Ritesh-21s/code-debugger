# AI CodePad

A lightweight desktop coding editor similar to Notepad but with advanced AI assistance built in.

## Features
- **File Explorer:** Manage files and folders directly from the sidebar.
- **Code Editor:** Includes syntax highlighting, line numbering, and dark mode.
- **AI Smart Suggestions:** As you type, the AI suggests the next words or block of code.
- **Prompt to Code:** Enter a prompt and get full code generated inside the editor.
- **Runner & Error Parser:** Run python, javascript, html files. Errors are caught and explained with a human-friendly description by AI.
- **Smart Tools:** AI features to Detect Logical Errors, Explain Code, Fix Errors, and Add Comments.

## Setup Instructions

1. **Install Python:** Ensure you have Python 3.8+ installed on your Windows machine.
2. **Install Libraries:** 
   Open your command prompt or terminal in the `AI_CodePad` directory and run:
   ```bash
   pip install -r requirements.txt
   ```
3. **API Key Setup:**
   - Launch the application: `python main.py`
   - Click the **Settings** (gear icon) in the UI.
   - You can enter your **Groq API Key** there to use the `llama-3.3-70b-versatile` model. (It is saved locally).
4. **Run Application:**
   ```bash
   python main.py
   ```

Enjoy writing code with your AI copilot!
