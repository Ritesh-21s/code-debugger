import re

class CommandParser:
    def __init__(self):
        # We define regex rules for simple, common CRUD commands.
        # Order matters!
        self.rules = [
            # Create file
            (r'^create\s+(?:a\s+)?(?:new\s+)?(?P<type_hint>\w+)?\s*file\s+(?P<name>[\w\.\-]+)(?:\s+(?:in|on|at|inside)\s+(?P<location>.+))?$', self._parse_create_file),
            
            # Create folder
            (r'^create\s+(?:a\s+)?(?:new\s+)?folder\s+(?:named\s+)?(?P<name>[\w\.\-]+)(?:\s+(?:in|on|at|inside)\s+(?P<location>.+))?$', self._parse_create_folder),
            
            # Delete file
            (r'^(?:delete|remove)\s+file\s+(?P<name>[\w\.\-]+)(?:\s+(?:from|in|on)\s+(?P<location>.+))?$', self._parse_delete_file),
            
            # Delete folder
            (r'^(?:delete|remove)\s+folder\s+(?P<name>[\w\.\-]+)(?:\s+(?:from|in|on)\s+(?P<location>.+))?$', self._parse_delete_folder),
            
            # Rename file
            (r'^rename\s+file\s+(?P<old_name>[\w\.\-]+)\s+to\s+(?P<new_name>[\w\.\-]+)(?:\s+in\s+(?P<location>.+))?$', self._parse_rename_file),
            
            # Rename folder
            (r'^rename\s+folder\s+(?P<old_name>[\w\.\-]+)\s+to\s+(?P<new_name>[\w\.\-]+)(?:\s+in\s+(?P<location>.+))?$', self._parse_rename_folder),
            
            # Move file
            (r'^move\s+file\s+(?P<name>[\w\.\-]+)\s+(?:from\s+(?P<source>.+)\s+)?to\s+(?P<destination>.+)$', self._parse_move_file),
            
            # Copy file
            (r'^copy\s+file\s+(?P<name>[\w\.\-]+)\s+(?:from\s+(?P<source>.+)\s+)?to\s+(?P<destination>.+)$', self._parse_copy_file),
            
            # Open file
            (r'^(?:open|read)\s+(?:file\s+)?(?P<name>[\w\.\-]+)(?:\s+(?:in|from)\s+(?P<location>.+))?$', self._parse_open_file),
            
            # Save file
            (r'^save\s+(?:current\s+)?file(?:\s+as\s+(?P<name>[\w\.\-]+))?(?:\s+in\s+(?P<location>.+))?$', self._parse_save_file),
            
            # Overwrite file
            (r'^overwrite\s+(?:file\s+)?(?P<name>[\w\.\-]+)(?:\s+with\s+(?:new\s+)?content)?(?:\s+in\s+(?P<location>.+))?$', self._parse_overwrite_file),
        ]

    def parse(self, command_text):
        """
        Parses text using Regex rules.
        Returns a dict representing the action, or None if no rules match.
        """
        command_text = command_text.strip().lower()
        
        for pattern, handler in self.rules:
            match = re.match(pattern, command_text, re.IGNORECASE)
            if match:
                return handler(match.groupdict())
                
        return None

    def _parse_create_file(self, groups):
        return {
            "action": "create_file",
            "name": groups.get("name"),
            "location": groups.get("location"),
            "type_hint": groups.get("type_hint")
        }

    def _parse_create_folder(self, groups):
        return {
            "action": "create_folder",
            "name": groups.get("name"),
            "location": groups.get("location")
        }

    def _parse_delete_file(self, groups):
        return {
            "action": "delete_file",
            "name": groups.get("name"),
            "location": groups.get("location")
        }

    def _parse_delete_folder(self, groups):
        return {
            "action": "delete_folder",
            "name": groups.get("name"),
            "location": groups.get("location")
        }

    def _parse_rename_file(self, groups):
        return {
            "action": "rename_file",
            "old_name": groups.get("old_name"),
            "new_name": groups.get("new_name"),
            "location": groups.get("location")
        }

    def _parse_rename_folder(self, groups):
        return {
            "action": "rename_folder",
            "old_name": groups.get("old_name"),
            "new_name": groups.get("new_name"),
            "location": groups.get("location")
        }

    def _parse_move_file(self, groups):
        return {
            "action": "move_file",
            "name": groups.get("name"),
            "source": groups.get("source"),
            "destination": groups.get("destination")
        }

    def _parse_copy_file(self, groups):
        return {
            "action": "copy_file",
            "name": groups.get("name"),
            "source": groups.get("source"),
            "destination": groups.get("destination")
        }

    def _parse_open_file(self, groups):
        return {
            "action": "open_file",
            "name": groups.get("name"),
            "location": groups.get("location")
        }

    def _parse_save_file(self, groups):
        return {
            "action": "save_file",
            "name": groups.get("name"),
            "location": groups.get("location")
        }

    def _parse_overwrite_file(self, groups):
        return {
            "action": "overwrite_file",
            "name": groups.get("name"),
            "location": groups.get("location")
        }
