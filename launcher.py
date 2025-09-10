import io
import os
import sys
import shutil
import zipfile
import tempfile
import runpy
from pathlib import Path
from urllib.request import Request, urlopen

# === CONFIG: change these four to your repo/branch ===
APP_NAME = "testShippingApp"             # Folder name under %LOCALAPPDATA%
OWNER    = "utkarshg17"    # e.g. "utkarshgupta"
REPO     = "testShippingApp"           # repo name
BRANCH   = "master"                # branch to pull from
# ================================================

ENTRY_PKG = "app"  # we run app/__main__.py

APP_HOME  = Path(os.getenv("LOCALAPPDATA") or Path.home()) / APP_NAME
CODE_DIR  = APP_HOME / "code"
LOCAL_VER = APP_HOME / "VERSION"

RAW_VER_URL = f"https://raw.githubusercontent.com/{OWNER}/{REPO}/{BRANCH}/VERSION"
ZIP_URL     = f"https://codeload.github.com/{OWNER}/{REPO}/zip/refs/heads/{BRANCH}"

def _get(url: str) -> bytes:
    """
    Basic HTTP GET with optional GitHub token.
    For private repos, set env var GITHUB_TOKEN with 'repo' read scopes.
    """
    token = os.getenv("GITHUB_TOKEN")
    headers = {"User-Agent": APP_NAME}
    if token:
        headers["Authorization"] = f"token {token}"
    req = Request(url, headers=headers)
    with urlopen(req) as r:
        return r.read()

def read_remote_version() -> str:
    try:
        return _get(RAW_VER_URL).decode("utf-8").strip()
    except Exception:
        return None  # offline or repo unreachable

def read_local_version() -> str:
    try:
        return LOCAL_VER.read_text(encoding="utf-8").strip()
    except Exception:
        return None

def install_from_branch_zip():
    APP_HOME.mkdir(parents=True, exist_ok=True)
    zbytes = _get(ZIP_URL)

    with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
        tmp_root = Path(tempfile.mkdtemp())
        zf.extractall(tmp_root)

        # The GitHub ZIP has a single top-level folder, e.g. "<REPO>-<BRANCH>..."
        top_dirs = [d for d in tmp_root.iterdir() if d.is_dir()]
        if not top_dirs:
            raise RuntimeError("Downloaded ZIP missing top-level directory.")
        src_root = top_dirs[0]

        # Copy into a staging dir, then atomically replace CODE_DIR
        new_dir = APP_HOME / "code_new"
        if new_dir.exists():
            shutil.rmtree(new_dir)
        shutil.copytree(src_root, new_dir)

        if CODE_DIR.exists():
            shutil.rmtree(CODE_DIR)
        new_dir.rename(CODE_DIR)

        # Copy VERSION into APP_HOME for quick local checks
        shutil.copy2(src_root / "VERSION", LOCAL_VER)

        # Clean up extracted temp
        shutil.rmtree(tmp_root, ignore_errors=True)

def run_app():
    sys.path.insert(0, str(CODE_DIR))  # import from the freshly pulled repo
    entry = CODE_DIR / ENTRY_PKG / "__main__.py"
    if not entry.exists():
        raise FileNotFoundError(f"Entrypoint not found: {entry}")
    runpy.run_path(str(entry), run_name="__main__")

def main():
    # First-time install if nothing exists yet
    if not CODE_DIR.exists() or not LOCAL_VER.exists():
        try:
            install_from_branch_zip()
        except Exception:
            # If first-time install fails, surface the error
            raise

    # Try to update if remote version differs
    try:
        remote_ver = read_remote_version()
        local_ver  = read_local_version()
        if remote_ver and (remote_ver != local_ver):
            install_from_branch_zip()
    except Exception:
        # Fail-open: keep running the currently installed version
        pass

    run_app()

if __name__ == "__main__":
    main()