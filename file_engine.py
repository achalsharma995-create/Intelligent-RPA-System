"""
file_engine.py
Core logic for the File Automation module: organize files into
type-based folders, and batch-rename files. Every action supports a
dry_run mode so the UI can show a preview before touching real files.
"""

import os
import shutil

# Extension -> category folder name
CATEGORY_MAP = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt"],
    "Spreadsheets": [".xls", ".xlsx", ".csv", ".ods"],
    "Presentations": [".ppt", ".pptx", ".odp"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Audio": [".mp3", ".wav", ".aac", ".flac"],
    "Video": [".mp4", ".mkv", ".avi", ".mov"],
    "Code": [".py", ".js", ".html", ".css", ".java", ".cpp", ".c", ".json"],
}


def _category_for(filename):
    ext = os.path.splitext(filename)[1].lower()
    for category, extensions in CATEGORY_MAP.items():
        if ext in extensions:
            return category
    return "Others"


def validate_folder(folder_path):
    """Raise a clear error if the folder path is unusable."""
    if not folder_path or not folder_path.strip():
        raise ValueError("Please enter a folder path.")
    if not os.path.isdir(folder_path):
        raise ValueError(f"Folder not found: {folder_path}")


def list_files(folder_path):
    """Return only files (not subfolders) directly inside folder_path."""
    validate_folder(folder_path)
    return [
        f for f in sorted(os.listdir(folder_path))
        if os.path.isfile(os.path.join(folder_path, f))
    ]


def plan_organize_by_type(folder_path):
    """
    Build a plan of {original_name: [current_path, new_path, category]}
    without moving anything yet. Used for both preview and execution.
    """
    validate_folder(folder_path)
    files = list_files(folder_path)

    plan = []
    for fname in files:
        category = _category_for(fname)
        src = os.path.join(folder_path, fname)
        dest_folder = os.path.join(folder_path, category)
        dest = os.path.join(dest_folder, fname)
        plan.append({
            "file": fname,
            "category": category,
            "source": src,
            "destination": dest,
        })
    return plan


def execute_organize_by_type(plan):
    """
    Actually move files according to a plan produced by
    plan_organize_by_type(). Returns a summary dict.
    Skips a move if a file with the same name already exists at the
    destination (to avoid silently overwriting data).
    """
    moved, skipped, errors = 0, 0, []

    for item in plan:
        dest_folder = os.path.dirname(item["destination"])
        try:
            os.makedirs(dest_folder, exist_ok=True)
            if os.path.exists(item["destination"]):
                skipped += 1
                continue
            shutil.move(item["source"], item["destination"])
            moved += 1
        except Exception as e:
            errors.append(f"{item['file']}: {e}")

    return {
        "total_files": len(plan),
        "moved": moved,
        "skipped": skipped,
        "errors": errors,
    }


def plan_batch_rename(folder_path, mode, text, start_number=1):
    """
    Build a rename plan without renaming anything yet.
    mode: 'prefix', 'suffix', or 'sequential'
    text: the prefix/suffix text, or the base name for 'sequential'
    """
    validate_folder(folder_path)
    files = list_files(folder_path)

    plan = []
    counter = start_number
    for fname in files:
        name, ext = os.path.splitext(fname)

        if mode == "prefix":
            new_name = f"{text}{fname}"
        elif mode == "suffix":
            new_name = f"{name}{text}{ext}"
        elif mode == "sequential":
            new_name = f"{text}_{counter}{ext}"
            counter += 1
        else:
            raise ValueError("mode must be 'prefix', 'suffix', or 'sequential'")

        plan.append({
            "old_name": fname,
            "new_name": new_name,
            "source": os.path.join(folder_path, fname),
            "destination": os.path.join(folder_path, new_name),
        })
    return plan


def execute_batch_rename(plan):
    """Actually rename files according to a plan. Returns a summary dict."""
    renamed, skipped, errors = 0, 0, []

    for item in plan:
        try:
            if item["old_name"] == item["new_name"]:
                skipped += 1
                continue
            if os.path.exists(item["destination"]):
                skipped += 1
                continue
            os.rename(item["source"], item["destination"])
            renamed += 1
        except Exception as e:
            errors.append(f"{item['old_name']}: {e}")

    return {
        "total_files": len(plan),
        "renamed": renamed,
        "skipped": skipped,
        "errors": errors,
    }
