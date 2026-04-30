import os

try:
    import autopep8
    _AUTOPEP8_AVAILABLE = True
except ImportError:
    _AUTOPEP8_AVAILABLE = False

try:
    import jsbeautifier
    _JSBEAUTIFIER_AVAILABLE = True
except ImportError:
    _JSBEAUTIFIER_AVAILABLE = False

try:
    import cssbeautifier
    _CSSBEAUTIFIER_AVAILABLE = True
except ImportError:
    _CSSBEAUTIFIER_AVAILABLE = False


def detect_language(file_name: str) -> str:
    """Detects the language of a file based on its extension."""
    if not file_name:
        return "other"
    ext = os.path.splitext(file_name)[1].lower()
    
    if ext == ".py":
        return "python"
    if ext in (".html", ".htm"):
        return "html"
    if ext == ".css":
        return "css"
    if ext in (".js", ".ts", ".jsx", ".tsx"):
        return "javascript"
    if ext == ".json":
        return "json"
    if ext in (".c", ".cpp", ".h", ".hpp"):
        return "c/c++"
    if ext == ".java":
        return "java"
        
    return "other"


def format_code(content: str, file_name: str) -> str:
    """
    Universally formats code based on the file name extension.
    Safely falls back to the original content on failure.
    """
    if not content:
        return content
        
    lang = detect_language(file_name)
    
    try:
        if lang == "python":
            return _format_python(content)
        elif lang == "html":
            return _format_html(content)
        elif lang == "css":
            return _format_css(content)
        elif lang == "javascript" or lang == "json":
            return _format_js(content)
        elif lang == "c/c++" or lang == "java":
            return _format_bracket(content)
        else:
            return _format_generic(content)
    except Exception as e:
        print(f"FormatterEngine Error formatting {file_name} ({lang}): {e}")
        return content


def _format_python(content: str) -> str:
    if not _AUTOPEP8_AVAILABLE:
        return _format_generic(content)
    return autopep8.fix_code(
        content,
        options={
            "max_line_length": 100,
            "aggressive": 1,
        }
    )


def _format_html(content: str) -> str:
    if not _JSBEAUTIFIER_AVAILABLE:
        return _format_generic(content)
    opts = jsbeautifier.default_options()
    opts.indent_size = 4
    opts.end_with_newline = True
    return jsbeautifier.beautify_html(content, opts)


def _format_css(content: str) -> str:
    if not _CSSBEAUTIFIER_AVAILABLE:
        return _format_generic(content)
    opts = cssbeautifier.default_options()
    opts.indent_size = 4
    opts.end_with_newline = True
    return cssbeautifier.beautify(content, opts)


def _format_js(content: str) -> str:
    if not _JSBEAUTIFIER_AVAILABLE:
        return _format_generic(content)
    opts = jsbeautifier.default_options()
    opts.indent_size = 4
    opts.end_with_newline = True
    return jsbeautifier.beautify(content, opts)


def _format_bracket(content: str) -> str:
    """
    A generic formatter for bracket-based languages like C, C++, Java.
    Maintains indentation levels based on { and } braces.
    """
    lines = content.split('\n')
    formatted = []
    indent_level = 0
    indent_str = "    "
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            formatted.append("")
            continue
            
        # Decrement indent if the line starts with a closing brace
        if stripped.startswith('}'):
            indent_level = max(0, indent_level - 1)
            
        # Check if it's a switch/case block which often behaves differently,
        # but for a basic generic formatter we stick to pure braces.
        
        # Apply indentation
        formatted.append((indent_str * indent_level) + stripped)
        
        # Increment indent for subsequent lines if this line ends with opening brace
        # Or contains unmatched opening braces
        open_braces = stripped.count('{')
        close_braces = stripped.count('}')
        if open_braces > close_braces:
            indent_level += (open_braces - close_braces)
        elif close_braces > open_braces and not stripped.startswith('}'):
             indent_level = max(0, indent_level - (close_braces - open_braces))
             
    # Ensure file ends with a newline
    res = "\n".join(formatted)
    if not res.endswith('\n'):
        res += '\n'
    return res


def _format_generic(content: str) -> str:
    """
    Basic fallback formatter.
    Strips trailing whitespace and empty trailing lines.
    """
    lines = content.split('\n')
    formatted = [line.rstrip() for line in lines]
    
    # Remove excessive blank lines
    cleaned = []
    prev_blank = False
    for line in formatted:
        is_blank = not line
        if is_blank and prev_blank:
            continue
        cleaned.append(line)
        prev_blank = is_blank
        
    res = "\n".join(cleaned)
    if not res.endswith('\n'):
        res += '\n'
    return res
