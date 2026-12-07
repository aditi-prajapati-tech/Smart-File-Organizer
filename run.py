import subprocess
import sys
import time
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


class RestartHandler(FileSystemEventHandler):
    def __init__(self, script_path):
        self.script_path = script_path
        self.process = None
        self.last_change = 0

    def start_app(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self.process.wait()

        self.process = subprocess.Popen(
            [sys.executable, str(self.script_path)],
            cwd=str(self.script_path.parent)
        )
        print("App started. Save main.py to restart.")

    def on_modified(self, event):
        if not event.is_directory and Path(event.src_path).name == "main.py":
            self.last_change = time.time()


def main():
    project_folder = Path(__file__).resolve().parent
    script_path = project_folder / "main.py"

    if not script_path.exists():
        print("Error: main.py was not found in this folder.")
        return

    handler = RestartHandler(script_path)

    observer = Observer()
    observer.schedule(handler, path=str(project_folder), recursive=False)
    observer.start()

    try:
        handler.start_app()

        while True:
            time.sleep(0.3)

            if handler.last_change and time.time() - handler.last_change > 1:
                handler.last_change = 0
                print("Code changed. Restarting app...")
                handler.start_app()

    except KeyboardInterrupt:
        print("Stopping app...")

    finally:
        observer.stop()
        observer.join()

        if handler.process and handler.process.poll() is None:
            handler.process.terminate()
            handler.process.wait()


if __name__ == "__main__":
    main()