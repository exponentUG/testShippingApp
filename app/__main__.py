import tkinter as tk
from pathlib import Path

def read_version() -> str:
    """
    Read the VERSION file that sits at the repository root.
    When run from the launcher, the repo root is CODE_DIR (downloaded).
    """
    try:
        return (Path(__file__).resolve().parents[1] / "VERSION").read_text(encoding="utf-8").strip()
    except Exception:
        return "0"

def main():
    ver = read_version()

    root = tk.Tk()
    root.title(f"DemoApp v{ver}")
    root.geometry("360x160")

    label = tk.Label(
        root,
        text=f"Version: {ver}",
        font=("Segoe UI", 16),
        padx=20,
        pady=20
    )
    label.pack(expand=True)

    root.mainloop()

if __name__ == "__main__":
    main()
