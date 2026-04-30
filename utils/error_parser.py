import re

def detect_error_type(stderr_output):
    """
    Parses standard error output and returns a generic programming error if found.
    This helps pre-process before sending to AI for human friendly explanation.
    """
    if not stderr_output:
        return None

    # Common Python Errors
    error_patterns = [
        r"(SyntaxError:.*)",
        r"(NameError:.*)",
        r"(TypeError:.*)",
        r"(ZeroDivisionError:.*)",
        r"(IndexError:.*)",
        r"(KeyError:.*)",
        r"(AttributeError:.*)",
        r"(ModuleNotFoundError:.*)",
        r"(IndentationError:.*)"
    ]

    for pattern in error_patterns:
        match = re.search(pattern, stderr_output)
        if match:
            return match.group(1)

    # For node / javascript
    if "ReferenceError" in stderr_output:
        lines = stderr_output.split("\n")
        for line in lines:
            if "ReferenceError" in line:
                return line.strip()

    return stderr_output.strip().split("\n")[-1] # fallback to last line

def generate_friendly_error_locally(raw_error):
    """
    Fallback if AI is not configured.
    """
    if "ZeroDivisionError" in raw_error:
        return "You tried dividing by zero. Use a non-zero denominator."
    if "NameError" in raw_error:
        return "You used a variable before creating or defining it."
    if "SyntaxError" in raw_error:
        return "You have a syntax error, like a missing colon, parenthesis, or quote."
    if "IndentationError" in raw_error:
        return "Your spaces/tabs are misaligned. Python is strict about indentation."
    if "ModuleNotFoundError" in raw_error:
        return "You are trying to import a module that is not installed or doesn't exist."
    return None
