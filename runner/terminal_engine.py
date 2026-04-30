import subprocess
import threading
import sys
import os

class TerminalEngine:
    def __init__(self, output_callback, error_callback=None, exit_callback=None):
        self.process = None
        self.output_callback = output_callback
        self.error_callback = error_callback
        self.exit_callback = exit_callback
        self.is_running = False
        self.last_output = [] # Store last few lines for error analysis

    def run_command(self, command, cwd=None):
        if self.is_running:
            self.stop_process()

        self.last_output = []
        self.is_running = True
        
        # Use shell=True for full command parsing (like 'npm install')
        # Handle Windows specific flags to hide console window
        kwargs = {}
        if os.name == 'nt':
            kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW

        try:
            self.process = subprocess.Popen(
                command,
                cwd=cwd,
                shell=True,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                **kwargs
            )

            # Start background thread to read output
            self.thread = threading.Thread(target=self._read_output, daemon=True)
            self.thread.start()
            
            return True
        except Exception as e:
            self.is_running = False
            self.output_callback(f"Failed to start process: {str(e)}\n")
            return False

    def send_input(self, text):
        if self.is_running and self.process and self.process.stdin:
            try:
                self.process.stdin.write(text + "\n")
                self.process.stdin.flush()
                self.output_callback(f"{text}\n") # Echo input
            except Exception as e:
                self.output_callback(f"Failed to send input: {str(e)}\n")

    def _read_output(self):
        try:
            for line in iter(self.process.stdout.readline, ''):
                if line:
                    self.output_callback(line)
                    self.last_output.append(line)
                    if len(self.last_output) > 50:
                        self.last_output.pop(0)
                        
            self.process.stdout.close()
            return_code = self.process.wait()
            self.is_running = False
            
            # If command failed, trigger error callback
            if return_code != 0 and self.error_callback:
                error_context = "".join(self.last_output[-30:]) # send last 30 lines
                self.error_callback(error_context, return_code)
                
            if self.exit_callback:
                self.exit_callback(return_code)

        except Exception as e:
            self.is_running = False
            self.output_callback(f"\nProcess error: {str(e)}\n")

    def stop_process(self):
        if self.is_running and self.process:
            try:
                # Use taskkill on Windows to kill process tree if needed, or terminate
                if os.name == 'nt':
                    subprocess.call(['taskkill', '/F', '/T', '/PID', str(self.process.pid)], 
                                    creationflags=subprocess.CREATE_NO_WINDOW)
                else:
                    self.process.terminate()
            except Exception as e:
                pass
            self.is_running = False
            self.process = None
            self.output_callback("\n[Process Stopped]\n")
