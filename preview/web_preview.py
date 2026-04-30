import os
import webbrowser

class WebPreview:
    @staticmethod
    def open_preview(project_folder):
        """
        Attempts to find and open index.html in the given project folder.
        """
        if not project_folder or not os.path.exists(project_folder):
            raise Exception("Project folder does not exist.")
            
        index_path = os.path.join(project_folder, "index.html")
        
        if os.path.exists(index_path):
            # Convert to a proper file:// URL for consistency across platforms
            file_url = f"file:///{os.path.abspath(index_path).replace(os.sep, '/')}"
            webbrowser.open(file_url)
            return True
        else:
            # Fallback: look for any .html file in the root
            for file in os.listdir(project_folder):
                if file.endswith(".html"):
                    path = os.path.join(project_folder, file)
                    file_url = f"file:///{os.path.abspath(path).replace(os.sep, '/')}"
                    webbrowser.open(file_url)
                    return True
                    
            raise Exception("No HTML file found in the project folder to preview.")
