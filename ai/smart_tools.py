import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from ai.ai_client import AIClient
from utils.error_parser import generate_friendly_error_locally
from utils.formatter_engine import format_code

class SmartTools:
    def __init__(self):
        self.client = AIClient()

    def _strip_markdown(self, text):
        """Removes the ```python and ``` wrappers from AI responses"""
        if text.startswith("```"):
            lines = text.split("\n")
            if len(lines) > 2:
                # remove first line (e.g. ```python) and last line (```)
                return "\n".join(lines[1:-1])
        return text

    def generate_code_from_prompt(self, prompt, language="python"):
        system_prompt = f"You are an expert {language} developer. Return ONLY valid, executable {language} code. No explanations, no markdown blocks if possible."
        resp = self.client.generate_completion(system_prompt, prompt, max_tokens=2048)
        
        if resp.startswith("Error:"):
            return resp
            
        code = self._strip_markdown(resp)
        # We don't have a filename here, but we have the language
        # format_code expects a filename to detect extension
        dummy_filename = f"generated.{language.replace('javascript', 'js')}"
        return format_code(code, dummy_filename)

    def explain_error(self, raw_error, code=""):
        if not raw_error:
            return ""
            
        # Optional: local fallback
        local_msg = generate_friendly_error_locally(raw_error)
        
        system_prompt = "You are a friendly, beginner-focused coding tutor. Explain the following error in human-readable terms. Provide a clear reason why it happened and a short way to fix it."
        user_prompt = f"I got this error:\n{raw_error}\n\nHere is my code:\n{code}"
        
        resp = self.client.generate_completion(system_prompt, user_prompt, max_tokens=512)
        if resp.startswith("Error:") and local_msg:
             return f"{local_msg} (Configure AI Key for better explanations)"
             
        return resp

    def detect_logical_errors(self, code, language="python"):
        system_prompt = f"You are a Senior {language} Engineer. Analyze the code for logical mistakes, infinite loops, off-by-one errors, or bad practices. Return a short, friendly summary of issues. If the code is perfect, say 'No logical errors detected!'"
        return self.client.generate_completion(system_prompt, code, max_tokens=512)

    def fix_code(self, code, raw_error="", language="python"):
        system_prompt = f"You are an expert {language} auto-fixer. Return ONLY the fully corrected code. Do NOT include markdown blocks. Do NOT include explanations."
        user_prompt = f"Fix the following code.\nCode:\n{code}\nError encountered:\n{raw_error}"
        resp = self.client.generate_completion(system_prompt, user_prompt)
        fixed_code = self._strip_markdown(resp)
        dummy_filename = f"fixed.{language.replace('javascript', 'js')}"
        return format_code(fixed_code, dummy_filename)

    def add_comments(self, code, language="python"):
        system_prompt = f"You are an expert {language} documentation writer. Add helpful, concise comments to this code. Return ONLY the code with comments, no markdown blocks."
        resp = self.client.generate_completion(system_prompt, code)
        commented_code = self._strip_markdown(resp)
        dummy_filename = f"commented.{language.replace('javascript', 'js')}"
        return format_code(commented_code, dummy_filename)
