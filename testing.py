import os

OUTPUT = "projec code.txt"
PROJECT_NAME = os.path.basename(os.getcwd())
IGNORE_DIRS = {".git", "node_modules", "target", "__pycache__", ".dart_tool", "build", "dist", ".venv", "venv"}
IGNORE_FILES = {OUTPUT, ".env", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "Cargo.lock"}
IGNORE_EXTS = {".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".exe", ".dll", ".so", ".bin", ".zip", ".db", ".sqlite"}
BINARY_NOTE_EXTS = {".png"}

def build_tree(root_dir, prefix=""):
    lines = []
    entries = sorted(
        e for e in os.listdir(root_dir)
        if e not in IGNORE_DIRS and e not in IGNORE_FILES
    )
    for i, entry in enumerate(entries):
        path = os.path.join(root_dir, entry)
        is_last = i == len(entries) - 1
        connector = "└── " if is_last else "├── "
        if os.path.isdir(path):
            lines.append(f"{prefix}{connector}{entry}/")
            extension = "    " if is_last else "│   "
            lines.extend(build_tree(path, prefix + extension))
        else:
            if os.path.splitext(entry)[1].lower() not in IGNORE_EXTS:
                lines.append(f"{prefix}{connector}{entry}")
    return lines

with open(OUTPUT, "w", encoding="utf-8") as out:
    out.write(f"PROJECT: {PROJECT_NAME}\n")
    out.write("=" * (9 + len(PROJECT_NAME)) + "\n\n")

    out.write("PROJECT TREE:\n")
    out.write(f"{PROJECT_NAME}/\n")
    for line in build_tree("."):
        out.write(line + "\n")
    out.write("\n" + "=" * 40 + "\n\n")

    for root, dirs, files in os.walk("."):
        dirs[:] = sorted(d for d in dirs if d not in IGNORE_DIRS)
        for f in sorted(files):
            ext = os.path.splitext(f)[1].lower()
            if f in IGNORE_FILES or ext in IGNORE_EXTS:
                continue
            path = os.path.join(root, f)
            out.write(f"\n===== {path} =====\n")
            if ext in BINARY_NOTE_EXTS:
                size_kb = os.path.getsize(path) / 1024
                out.write(f"[Asset gambar {ext} - {size_kb:.1f} KB]\n")
                continue
            try:
                with open(path, "r", encoding="utf-8") as src:
                    out.write(src.read() + "\n")
            except Exception:
                out.write("[File biner atau tidak dapat dibaca sebagai UTF-8]\n")

print(f"Selesai! {OUTPUT} berhasil diupdate.")

