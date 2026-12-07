import os
import shutil
import threading
import tkinter as tk

from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from datetime import datetime

# APP CONFIGURATION
APP_TITLE = "Smart File Organizer"

WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 750

BG_COLOR = "#17191f"
SIDEBAR_COLOR = "#20232b"
CARD_COLOR = "#252932"
ROW_COLOR = "#20232b"
ACCENT_COLOR = "#3b82f6"
TEXT_COLOR = "#f3f4f6"
MUTED_COLOR = "#9ca3af"
BORDER_COLOR = "#353a45"

# FILE CATEGORIES
FILE_CATEGORIES = {
    "Images": [
        ".png", ".jpg", ".jpeg", ".gif",
        ".bmp", ".webp", ".svg", ".ico"
    ],

    "Documents": [
        ".pdf", ".doc", ".docx", ".txt",
        ".rtf", ".odt", ".xls", ".xlsx",
        ".ppt", ".pptx", ".csv"
    ],

    "Videos": [
        ".mp4", ".mkv", ".mov", ".avi",
        ".wmv", ".flv", ".webm"
    ],

    "Audio": [
        ".mp3", ".wav", ".aac", ".flac",
        ".ogg", ".m4a", ".wma"
    ],

    "Archives": [
        ".zip", ".rar", ".7z", ".tar",
        ".gz", ".bz2"
    ],

    "Code": [
        ".py", ".js", ".ts", ".jsx", ".tsx",
        ".html", ".css", ".json", ".java",
        ".cpp", ".c", ".cs", ".php",
        ".go", ".rs", ".sql"
    ]
}

# HELPER FUNCTIONS
def get_category(file_path):
    """Return a category based on the file extension."""

    extension = Path(file_path).suffix.lower()

    for category, extensions in FILE_CATEGORIES.items():
        if extension in extensions:
            return category

    return "Others"


def get_unique_path(destination):
    """Return a unique path without overwriting an existing file."""

    destination = Path(destination)

    if not destination.exists():
        return destination

    parent = destination.parent
    stem = destination.stem
    suffix = destination.suffix

    counter = 1

    while True:
        new_destination = parent / f"{stem}_{counter}{suffix}"

        if not new_destination.exists():
            return new_destination

        counter += 1


def format_size(size):
    """Convert bytes into a readable file size."""

    if size < 1024:
        return f"{size} B"

    if size < 1024 ** 2:
        return f"{size / 1024:.1f} KB"

    if size < 1024 ** 3:
        return f"{size / (1024 ** 2):.1f} MB"

    return f"{size / (1024 ** 3):.1f} GB"

# MAIN APPLICATION
class FileOrganizerApp(tk.Tk):

    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(1000, 650)
        self.configure(bg=BG_COLOR)

        # Application data
        self.selected_folder = None
        self.all_files = []
        self.filtered_files = []

        # Undo history
        self.history = []

        # Activity history
        self.activity_logs = []

        # Current filters
        self.current_category = "All Files"
        self.search_var = tk.StringVar(value="")

        # Prevent overlapping operations
        self.is_busy = False

        # Category buttons
        self.category_buttons = {}

        # Configure ttk styling
        self.configure_styles()

        # Build interface
        self.create_layout()
        self.create_sidebar()
        self.create_main_content()

        # Update search results when the search changes
        self.search_var.trace_add(
            "write",
            lambda *_: self.apply_filters()
        )

        self.log_activity("Application started")

    def configure_styles(self):

        style = ttk.Style(self)

        style.theme_use("clam")

        style.configure(
            "Treeview",
            background=CARD_COLOR,
            foreground=TEXT_COLOR,
            fieldbackground=CARD_COLOR,
            rowheight=38,
            borderwidth=0,
            font=("Arial", 10)
        )

        style.configure(
            "Treeview.Heading",
            background=SIDEBAR_COLOR,
            foreground=TEXT_COLOR,
            font=("Arial", 10, "bold"),
            padding=12,
            relief="flat"
        )

        style.map(
            "Treeview",
            background=[("selected", ACCENT_COLOR)],
            foreground=[("selected", "#ffffff")]
        )

        style.map(
            "Treeview.Heading",
            background=[("active", "#303541")]
        )

        style.configure(
            "Vertical.TScrollbar",
            background=SIDEBAR_COLOR,
            troughcolor=BG_COLOR,
            arrowcolor=TEXT_COLOR
        )

        style.configure(
            "Horizontal.TProgressbar",
            background=ACCENT_COLOR,
            troughcolor=CARD_COLOR,
            bordercolor=CARD_COLOR,
            lightcolor=ACCENT_COLOR,
            darkcolor=ACCENT_COLOR
        )
        # =========================
    # MAIN LAYOUT
    # =========================

    def create_layout(self):

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = tk.Frame(
            self,
            bg=SIDEBAR_COLOR,
            width=220
        )

        self.sidebar.grid(
            row=0,
            column=0,
            sticky="ns"
        )

        self.sidebar.grid_propagate(False)

        # Main content
        self.main_frame = tk.Frame(
            self,
            bg=BG_COLOR
        )

        self.main_frame.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=20,
            pady=20
        )

        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(3, weight=1)

   
    # SIDEBAR
    def create_sidebar(self):

        logo = tk.Label(
            self.sidebar,
            text="📁 File Organizer",
            font=("Arial", 17, "bold"),
            bg=SIDEBAR_COLOR,
            fg=TEXT_COLOR
        )

        logo.pack(
            padx=15,
            pady=(25, 30)
        )

        self.nav_button(
            "▦  All Files",
            "All Files"
        )

        category_label = tk.Label(
            self.sidebar,
            text="CATEGORIES",
            font=("Arial", 10, "bold"),
            bg=SIDEBAR_COLOR,
            fg=MUTED_COLOR
        )

        category_label.pack(
            anchor="w",
            padx=20,
            pady=(25, 10)
        )

        self.category_button("🖼", "Images", "Images")
        self.category_button("📄", "Documents", "Documents")
        self.category_button("🎬", "Videos", "Videos")
        self.category_button("🎵", "Audio", "Audio")
        self.category_button("📦", "Archives", "Archives")
        self.category_button("💻", "Code", "Code")
        self.category_button("📂", "Others", "Others")

        # Bottom navigation
        bottom_frame = tk.Frame(
            self.sidebar,
            bg=SIDEBAR_COLOR
        )

        bottom_frame.pack(
            side="bottom",
            fill="x",
            padx=10,
            pady=20
        )

        self.nav_button(
            "🕘  Activity",
            "Activity",
            parent=bottom_frame
        )

    # NAVIGATION BUTTON
    def nav_button(
        self,
        text,
        category,
        parent=None
    ):

        if parent is None:
            parent = self.sidebar

        button = tk.Button(
            parent,
            text=text,
            anchor="w",
            font=("Arial", 10),
            bg=SIDEBAR_COLOR,
            fg=TEXT_COLOR,
            activebackground="#343946",
            activeforeground=TEXT_COLOR,
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=12,
            pady=10,
            command=lambda: self.select_category(category)
        )

        button.pack(
            fill="x",
            padx=5,
            pady=2
        )
    # CATEGORY BUTTON
    def category_button(
        self,
        icon,
        category,
        category_key
    ):

        button = tk.Button(
            self.sidebar,
            text=f"{icon}  {category}",
            anchor="w",
            font=("Arial", 10),
            bg=SIDEBAR_COLOR,
            fg=TEXT_COLOR,
            activebackground="#343946",
            activeforeground=TEXT_COLOR,
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=12,
            pady=9,
            command=lambda: self.select_category(category_key)
        )

        button.pack(
            fill="x",
            padx=12,
            pady=2
        )

        self.category_buttons[category_key] = button


    def create_main_content(self):

        # Header
        header_frame = tk.Frame(
            self.main_frame,
            bg=BG_COLOR
        )

        header_frame.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 20)
        )

        header_frame.grid_columnconfigure(0, weight=1)

        self.heading = tk.Label(
            header_frame,
            text="All Files",
            font=("Arial", 25, "bold"),
            bg=BG_COLOR,
            fg=TEXT_COLOR
        )

        self.heading.grid(
            row=0,
            column=0,
            sticky="w"
        )

        self.folder_label = tk.Label(
            header_frame,
            text="Select a folder to get started",
            font=("Arial", 10),
            bg=BG_COLOR,
            fg=MUTED_COLOR,
            anchor="w"
        )

        self.folder_label.grid(
            row=1,
            column=0,
            sticky="w",
            pady=(5, 0)
        )

        self.select_folder_button = tk.Button(
            header_frame,
            text="📂 Select Folder",
            font=("Arial", 10, "bold"),
            bg=ACCENT_COLOR,
            fg="white",
            activebackground="#2563eb",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=15,
            pady=10,
            command=self.select_folder
        )

        self.select_folder_button.grid(
            row=0,
            column=1,
            rowspan=2,
            padx=(10, 0)
        )

        # Statistics cards
        self.stats_frame = tk.Frame(
            self.main_frame,
            bg=BG_COLOR
        )

        self.stats_frame.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 20)
        )

        for column in range(3):
            self.stats_frame.grid_columnconfigure(
                column,
                weight=1
            )

        self.total_value = self.create_stat_card(
            self.stats_frame,
            0,
            "Total Files",
            "0"
        )

        self.category_value = self.create_stat_card(
            self.stats_frame,
            1,
            "Categories",
            "0"
        )

        self.organized_value = self.create_stat_card(
            self.stats_frame,
            2,
            "Files Organized",
            "0"
        )

        # Search and action toolbar
        self.toolbar = tk.Frame(
            self.main_frame,
            bg=BG_COLOR
        )

        self.toolbar.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(0, 15)
        )

        self.toolbar.grid_columnconfigure(0, weight=1)

        self.search_entry = tk.Entry(
            self.toolbar,
            textvariable=self.search_var,
            font=("Arial", 11),
            bg=CARD_COLOR,
            fg=TEXT_COLOR,
            insertbackground=TEXT_COLOR,
            relief="flat",
            bd=0
        )

        self.search_entry.grid(
            row=0,
            column=0,
            sticky="ew",
            ipady=11,
            padx=(0, 10)
        )

        self.search_entry.insert(0, "")

        # Undo button
        self.undo_button = tk.Button(
            self.toolbar,
            text="↩ Undo",
            font=("Arial", 10, "bold"),
            bg=CARD_COLOR,
            fg=TEXT_COLOR,
            activebackground="#343946",
            activeforeground=TEXT_COLOR,
            relief="flat",
            cursor="hand2",
            padx=15,
            pady=9,
            command=self.undo_organization,
            state="disabled"
        )

        self.undo_button.grid(
            row=0,
            column=1,
            padx=(0, 10)
        )

        # Organize button
        self.organize_button = tk.Button(
            self.toolbar,
            text="Organize Files",
            font=("Arial", 10, "bold"),
            bg=ACCENT_COLOR,
            fg="white",
            activebackground="#2563eb",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=15,
            pady=9,
            command=self.organize_files
        )

        self.organize_button.grid(
            row=0,
            column=2
        )

        # File table container
        self.table_frame = tk.Frame(
            self.main_frame,
            bg=CARD_COLOR,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )

        self.table_frame.grid(
            row=3,
            column=0,
            sticky="nsew"
        )

        self.table_frame.grid_columnconfigure(0, weight=1)
        self.table_frame.grid_rowconfigure(0, weight=1)

        self.create_file_table()

        # Footer
        self.footer_frame = tk.Frame(
            self.main_frame,
            bg=BG_COLOR
        )

        self.footer_frame.grid(
            row=4,
            column=0,
            sticky="ew",
            pady=(15, 0)
        )

        self.footer_frame.grid_columnconfigure(0, weight=1)

        self.progress_bar = ttk.Progressbar(
            self.footer_frame,
            orient="horizontal",
            mode="determinate",
            maximum=100
        )

        self.progress_bar.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 15)
        )

        self.status_value = tk.Label(
            self.footer_frame,
            text="Ready",
            font=("Arial", 9),
            bg=BG_COLOR,
            fg=MUTED_COLOR
        )

        self.status_value.grid(
            row=0,
            column=1
        )

    

    def create_stat_card(
        self,
        parent,
        column,
        title,
        value
    ):

        card = tk.Frame(
            parent,
            bg=CARD_COLOR,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )

        card.grid(
            row=0,
            column=column,
            sticky="ew",
            padx=(0 if column == 0 else 8, 0),
            ipady=5
        )

        title_label = tk.Label(
            card,
            text=title,
            font=("Arial", 10),
            bg=CARD_COLOR,
            fg=MUTED_COLOR
        )

        title_label.pack(
            anchor="w",
            padx=15,
            pady=(15, 5)
        )

        value_label = tk.Label(
            card,
            text=value,
            font=("Arial", 23, "bold"),
            bg=CARD_COLOR,
            fg=TEXT_COLOR
        )

        value_label.pack(
            anchor="w",
            padx=15,
            pady=(0, 15)
        )

        return value_label

   
    # FILE TABLE
    def create_file_table(self):

        columns = (
            "name",
            "category",
            "extension",
            "size"
        )

        self.file_table = ttk.Treeview(
            self.table_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )

        self.file_table.heading(
            "name",
            text="File Name"
        )

        self.file_table.heading(
            "category",
            text="Category"
        )

        self.file_table.heading(
            "extension",
            text="Extension"
        )

        self.file_table.heading(
            "size",
            text="Size"
        )

        self.file_table.column(
            "name",
            width=350,
            minwidth=180,
            anchor="w"
        )

        self.file_table.column(
            "category",
            width=150,
            minwidth=100,
            anchor="w"
        )

        self.file_table.column(
            "extension",
            width=120,
            minwidth=80,
            anchor="w"
        )

        self.file_table.column(
            "size",
            width=100,
            minwidth=80,
            anchor="w"
        )

        scrollbar = ttk.Scrollbar(
            self.table_frame,
            orient="vertical",
            command=self.file_table.yview
        )

        self.file_table.configure(
            yscrollcommand=scrollbar.set
        )

        self.file_table.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        scrollbar.grid(
            row=0,
            column=1,
            sticky="ns"
        )
       
    # SELECT FOLDER
    def select_folder(self):

        if self.is_busy:
            return

        folder = filedialog.askdirectory(
            title="Select a folder to organize"
        )

        if not folder:
            return

        self.selected_folder = Path(folder)

        self.folder_label.configure(
            text=str(self.selected_folder)
        )

        self.current_category = "All Files"
        self.heading.configure(text="All Files")

        self.scan_folder()

   
    # SCAN FOLDER
    def scan_folder(self):

        if not self.selected_folder:
            return

        self.all_files = []

        try:

            for item in self.selected_folder.iterdir():

                # Skip hidden files and directories
                if item.name.startswith("."):
                    continue

                # Only include files directly inside this folder
                if not item.is_file():
                    continue

                try:
                    file_size = item.stat().st_size
                except OSError:
                    file_size = 0

                self.all_files.append({
                    "path": item,
                    "name": item.name,
                    "category": get_category(item),
                    "extension": item.suffix.lower() or "No extension",
                    "size": file_size
                })

        except Exception as error:

            messagebox.showerror(
                "Folder Error",
                f"Could not read the selected folder:\n\n{error}"
            )

            return

        self.all_files.sort(
            key=lambda file_data: file_data["name"].lower()
        )

        self.apply_filters()
        self.update_statistics()

        self.status_value.configure(
            text=f"{len(self.all_files)} files found"
        )

        self.log_activity(
            f"Scanned folder: {self.selected_folder}"
        )

    
    # CATEGORY SELECTION
    def select_category(self, category):

        if category == "Activity":
            self.show_activity()
            return

        self.current_category = category

        self.heading.configure(
            text=category
        )

        self.apply_filters()

        self.log_activity(
            f"Selected category: {category}"
        )

    # SEARCH AND FILTER
    def apply_filters(self):

        search_text = self.search_var.get().strip().lower()

        self.filtered_files = []

        for file_data in self.all_files:

            # Apply category filter
            if self.current_category != "All Files":

                if file_data["category"] != self.current_category:
                    continue

            # Search filename, category, and extension
            searchable_text = " ".join([
                file_data["name"],
                file_data["category"],
                file_data["extension"]
            ]).lower()

            if search_text and search_text not in searchable_text:
                continue

            self.filtered_files.append(file_data)

        self.refresh_table()

        if self.selected_folder and not self.is_busy:

            self.status_value.configure(
                text=f"{len(self.filtered_files)} of "
                     f"{len(self.all_files)} files"
            )

    # REFRESH FILE TABLE
    def refresh_table(self):

        # Clear existing rows
        for item in self.file_table.get_children():
            self.file_table.delete(item)

        # Show an empty-state message
        if not self.filtered_files:

            self.file_table.insert(
                "",
                "end",
                values=(
                    "No files found",
                    "-",
                    "-",
                    "-"
                )
            )

            return

        # Insert filtered files
        for index, file_data in enumerate(self.filtered_files):

            self.file_table.insert(
                "",
                "end",
                iid=f"file_{index}",
                values=(
                    file_data["name"],
                    file_data["category"],
                    file_data["extension"],
                    format_size(file_data["size"])
                )
            )

    # UPDATE STATISTICS
    

    def update_statistics(self):

        total_files = len(self.all_files)

        category_count = len({
            file_data["category"]
            for file_data in self.all_files
        })

        organized_files = sum(
            len(batch["files"])
            for batch in self.history
        )

        self.total_value.configure(
            text=str(total_files)
        )

        self.category_value.configure(
            text=str(category_count)
        )

        self.organized_value.configure(
            text=str(organized_files)
        )

   
    # ACTIVITY LOG
    def log_activity(self, message):

        timestamp = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        self.activity_logs.append(
            f"[{timestamp}] {message}"
        )

   
    # SHOW ACTIVITY HISTORY
   
    def show_activity(self):

        activity_window = tk.Toplevel(self)

        activity_window.title("Activity History")
        activity_window.geometry("700x450")
        activity_window.configure(bg=BG_COLOR)

        activity_window.transient(self)

        title = tk.Label(
            activity_window,
            text="Activity History",
            font=("Arial", 20, "bold"),
            bg=BG_COLOR,
            fg=TEXT_COLOR
        )

        title.pack(
            padx=20,
            pady=(20, 10),
            anchor="w"
        )

        text_frame = tk.Frame(
            activity_window,
            bg=BG_COLOR
        )

        text_frame.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=(0, 20)
        )

        scrollbar = tk.Scrollbar(text_frame)

        scrollbar.pack(
            side="right",
            fill="y"
        )

        activity_text = tk.Text(
            text_frame,
            wrap="word",
            font=("Consolas", 10),
            bg=CARD_COLOR,
            fg=TEXT_COLOR,
            insertbackground=TEXT_COLOR,
            relief="flat",
            yscrollcommand=scrollbar.set
        )

        activity_text.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.configure(
            command=activity_text.yview
        )

        if self.activity_logs:

            activity_text.insert(
                "1.0",
                "\n".join(reversed(self.activity_logs))
            )

        else:

            activity_text.insert(
                "1.0",
                "No activity recorded yet."
            )

        activity_text.configure(
            state="disabled"
        )
       
    # ORGANIZE FILES
   

    def organize_files(self):

        if self.is_busy:
            return

        if not self.selected_folder:

            messagebox.showwarning(
                "No Folder Selected",
                "Please select a folder first."
            )

            return

        if not self.all_files:

            messagebox.showinfo(
                "No Files",
                "There are no files to organize."
            )

            return

        confirm = messagebox.askyesno(
            "Organize Files",
            "Files will be moved into category folders.\n\n"
            "For example:\n"
            "Images/\n"
            "Documents/\n"
            "Videos/\n"
            "Audio/\n"
            "Code/\n"
            "Others/\n\n"
            "You can use Undo to reverse the last operation.\n\n"
            "Do you want to continue?"
        )

        if not confirm:
            return

        # Capture the folder and files for this operation
        folder = self.selected_folder
        files_to_organize = list(self.all_files)

        self.set_busy(True)

        self.progress_bar["value"] = 0

        self.status_value.configure(
            text="Organizing files..."
        )

        worker = threading.Thread(
            target=self._organize_worker,
            args=(folder, files_to_organize),
            daemon=True
        )

        worker.start()

   
    # SET BUSY STATE
    def set_busy(self, busy):

        self.is_busy = busy

        state = "disabled" if busy else "normal"

        self.organize_button.configure(
            state=state
        )

        self.select_folder_button.configure(
            state=state
        )

        self.undo_button.configure(
            state=(
                "normal"
                if self.history and not busy
                else "disabled"
            )
        )

  
    # ORGANIZATION WORKER
    def _organize_worker(
        self,
        folder,
        files_to_organize
    ):

        moved_files = []
        errors = []

        total = len(files_to_organize)

        for index, file_data in enumerate(files_to_organize):

            source = Path(file_data["path"])

            try:

                # Skip files that no longer exist
                if not source.is_file():
                    continue

                # Determine category
                category = get_category(source)

                # Create category folder
                destination_folder = folder / category

                destination_folder.mkdir(
                    parents=True,
                    exist_ok=True
                )

                # Prevent overwriting existing files
                destination = get_unique_path(
                    destination_folder / source.name
                )

                # Move file
                shutil.move(
                    str(source),
                    str(destination)
                )

                # Record original and destination paths
                moved_files.append({
                    "source": source,
                    "destination": destination
                })

            except Exception as error:

                errors.append(
                    f"{source.name}: {error}"
                )

            # Update progress on the Tkinter main thread
            progress = (
                (index + 1) / total * 100
                if total
                else 100
            )

            self.after(
                0,
                lambda value=progress:
                    self.progress_bar.configure(value=value)
            )

        # Return results to the main thread
        self.after(
            0,
            lambda: self.finish_organization(
                moved_files,
                errors
            )
        )


    def finish_organization(
        self,
        moved_files,
        errors
    ):

        if moved_files:

            self.history.append({
                "files": moved_files,
                "timestamp": datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            })

            self.log_activity(
                f"Organized {len(moved_files)} files"
            )

        for error in errors:

            self.log_activity(
                f"Organization error: {error}"
            )

        # Restore UI controls
        self.set_busy(False)

        self.progress_bar.configure(
            value=100
        )

        # Refresh the folder contents
        self.scan_folder()
        self.update_statistics()

        if errors:

            self.status_value.configure(
                text="Completed with errors"
            )

            messagebox.showwarning(
                "Organization Completed",
                f"Successfully moved: {len(moved_files)} files\n"
                f"Failed: {len(errors)} files\n\n"
                "Open Activity to review the errors."
            )

        else:

            self.status_value.configure(
                text="Organization completed"
            )

            messagebox.showinfo(
                "Success",
                f"Successfully organized "
                f"{len(moved_files)} files."
            )

    
    # UNDO ORGANIZATION
    def undo_organization(self):

        if self.is_busy:
            return

        if not self.history:

            messagebox.showinfo(
                "Nothing to Undo",
                "There is no organization operation to undo."
            )

            return

        # Select the most recent operation
        batch = self.history[-1]

        confirm = messagebox.askyesno(
            "Undo Organization",
            "Undo the most recent organization operation?\n\n"
            f"Files to restore: {len(batch['files'])}"
        )

        if not confirm:
            return

        self.set_busy(True)

        self.progress_bar.configure(
            value=0
        )

        self.status_value.configure(
            text="Undoing organization..."
        )

        worker = threading.Thread(
            target=self._undo_worker,
            args=(batch,),
            daemon=True
        )

        worker.start()

   
    # UNDO WORKER
    def _undo_worker(self, batch):

        restored_records = []
        errors = []

        files_to_restore = list(
            reversed(batch["files"])
        )

        total = len(files_to_restore)

        for index, file_record in enumerate(files_to_restore):

            organized_path = Path(
                file_record["destination"]
            )

            original_path = Path(
                file_record["source"]
            )

            try:

                # Check whether the organized file still exists
                if not organized_path.is_file():

                    errors.append(
                        f"File not found: {organized_path.name}"
                    )

                    continue

                # Recreate the original directory if necessary
                original_path.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                # Never overwrite an existing file
                restore_path = get_unique_path(
                    original_path
                )

                # Restore the file
                shutil.move(
                    str(organized_path),
                    str(restore_path)
                )

                # Remember which history entry was restored
                restored_records.append(file_record)

            except Exception as error:

                errors.append(
                    f"{organized_path.name}: {error}"
                )

            progress = (
                (index + 1) / total * 100
                if total
                else 100
            )

            self.after(
                0,
                lambda value=progress:
                    self.progress_bar.configure(value=value)
            )

        self.after(
            0,
            lambda: self.finish_undo(
                batch,
                restored_records,
                errors
            )
        )
    def finish_undo(
        self,
        batch,
        restored_records,
        errors
    ):

        # Identify successfully restored records
        restored_ids = {
            id(record)
            for record in restored_records
        }

        # Keep only files that were not restored
        batch["files"] = [
            record
            for record in batch["files"]
            if id(record) not in restored_ids
        ]

        # Remove completed batches from history
        if not batch["files"]:

            if self.history and self.history[-1] is batch:
                self.history.pop()

        for error in errors:

            self.log_activity(
                f"Undo error: {error}"
            )

        self.log_activity(
            f"Undo restored {len(restored_records)} files"
        )

        # Restore UI controls
        self.set_busy(False)

        self.progress_bar.configure(
            value=100
        )

        # Refresh the current folder
        self.scan_folder()
        self.update_statistics()

        if errors:

            self.status_value.configure(
                text="Undo completed with errors"
            )

            messagebox.showwarning(
                "Undo Completed",
                f"Successfully restored: {len(restored_records)} files\n"
                f"Could not restore: {len(errors)} files\n\n"
                "You can try Undo again for the remaining files."
            )

        else:

            self.status_value.configure(
                text="Undo completed"
            )

            messagebox.showinfo(
                "Undo Successful",
                f"Successfully restored "
                f"{len(restored_records)} files."
            )

# RUN APPLICATION

if __name__ == "__main__":

    app = FileOrganizerApp()

    app.mainloop()