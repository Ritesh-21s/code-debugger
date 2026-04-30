import json

def extract_json(response_text):
    """
    Robustly extracts a JSON object from a string that might contain
    markdown fences, <think> tags, conversational text, etc.
    It looks for the outermost {} block.
    """
    if not response_text:
        return None

    # First, try to just load it (in case it's already clean)
    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        pass

    # Clean markdown fences specifically if present
    text = response_text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
        
    if text.endswith("```"):
        text = text[:-3]
        
    # Try parsing again after strip
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass

    # If that fails, aggressively find the first '{' and last '}'
    start_idx = response_text.find('{')
    end_idx = response_text.rfind('}')
    
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        json_str = response_text[start_idx:end_idx + 1]
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            print(f"Aggressive JSON extraction failed: {e}")
            
    return None
