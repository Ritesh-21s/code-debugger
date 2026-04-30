import subprocess
import os

class CodeRunner:
    def __init__(self):
        pass

    def run_code(self, filepath):
        """
        Executes code based on file extension.
        Returns a tuple: (stdout, stderr)
        """
        if not filepath or not os.path.exists(filepath):
            return "", "Error: File does not exist or is not saved."

        ext = os.path.splitext(filepath)[1].lower()

        command = []
        if ext == '.py':
            command = ['python', filepath]
        elif ext == '.js':
            command = ['node', filepath]
        elif ext == '.html':
            # For HTML, we can try to open it in edge/chrome or default browser
            import webbrowser
            webbrowser.open('file://' + os.path.realpath(filepath))
            return "Opened in default web browser.", ""
        elif ext == '.java':
            # Compile and run Java
            # Simplistic approach for single file
            class_name = os.path.splitext(os.path.basename(filepath))[0]
            dir_name = os.path.dirname(filepath)
            
            compile_cmd = ['javac', filepath]
            try:
                compile_process = subprocess.run(compile_cmd, capture_output=True, text=True)
                if compile_process.returncode != 0:
                    return "", compile_process.stderr
                
                # Now run
                run_cmd = ['java', '-cp', dir_name, class_name]
                run_process = subprocess.run(run_cmd, capture_output=True, text=True, timeout=10)
                return run_process.stdout, run_process.stderr
            except Exception as e:
                return "", str(e)
                
        elif ext == '.cpp':
            # Needs g++
            out_exe = os.path.splitext(filepath)[0] + ".exe"
            compile_cmd = ['g++', filepath, '-o', out_exe]
            try:
                compile_process = subprocess.run(compile_cmd, capture_output=True, text=True)
                if compile_process.returncode != 0:
                    return "", compile_process.stderr
                
                # Now run
                run_cmd = [out_exe]
                run_process = subprocess.run(run_cmd, capture_output=True, text=True, timeout=10)
                return run_process.stdout, run_process.stderr
            except Exception as e:
                return "", str(e)
        else:
            return "", "Unsupported file type for running."

        # Execute command (Python, JS)
        try:
            process = subprocess.run(command, capture_output=True, text=True, timeout=10)
            return process.stdout, process.stderr
        except subprocess.TimeoutExpired:
            return "", "Execution timed out (10s limit)."
        except Exception as e:
            return "", f"Execution Error: {str(e)}"
