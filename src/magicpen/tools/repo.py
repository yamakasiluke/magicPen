import json
import shutil
import subprocess
from pathlib import Path

from langchain_core.tools import tool

EXCLUDED_PARTS = {".git", ".magicpen", ".pytest_cache", ".ruff_cache", ".venv", "__pycache__"}


def _resolve_root(root: str) -> Path:
    root_path = Path(root).expanduser().resolve()
    if not root_path.exists() or not root_path.is_dir():
        raise ValueError(f"Repository root does not exist: {root}")
    return root_path


def _is_visible_repo_path(path: Path, root: Path) -> bool:
    relative = path.relative_to(root)
    return not any(part in EXCLUDED_PARTS for part in relative.parts)


@tool
def list_files(root: str, glob: str = "**/*", limit: int = 80) -> str:
    """List repository files under a root path."""
    root_path = _resolve_root(root)
    paths = root_path.rglob("*") if glob == "**/*" else root_path.glob(glob)
    files = sorted(
        str(path.relative_to(root_path))
        for path in paths
        if path.is_file() and _is_visible_repo_path(path, root_path)
    )
    payload = {"root": str(root_path), "files": files[:limit], "truncated": len(files) > limit}
    return json.dumps(payload, indent=2)


@tool
def read_text_file(root: str, path: str, max_chars: int = 12000) -> str:
    """Read a text file from the repository root."""
    root_path = _resolve_root(root)
    file_path = (root_path / path).resolve()
    if not file_path.is_relative_to(root_path):
        raise ValueError("Path must stay inside the repository root.")
    if not file_path.exists() or not file_path.is_file():
        raise ValueError(f"File does not exist: {path}")
    content = file_path.read_text(encoding="utf-8", errors="replace")
    return content[:max_chars]


@tool
def search_text(root: str, query: str, glob: str = "**/*", limit: int = 40) -> str:
    """Search repository text for a query string."""
    root_path = _resolve_root(root)
    rg = shutil.which("rg")
    if rg:
        command = [rg, "--line-number", "--no-heading", "--glob", glob, query, str(root_path)]
        completed = subprocess.run(command, capture_output=True, text=True, timeout=15, check=False)
        lines = completed.stdout.splitlines()[:limit]
        truncated = len(completed.stdout.splitlines()) > limit
        return json.dumps({"matches": lines, "truncated": truncated})

    matches: list[str] = []
    for file_path in root_path.rglob("*"):
        if not file_path.is_file() or not _is_visible_repo_path(file_path, root_path):
            continue
        try:
            content_lines = file_path.read_text(encoding="utf-8").splitlines()
            for line_number, line in enumerate(content_lines, 1):
                if query.lower() in line.lower():
                    matches.append(f"{file_path.relative_to(root_path)}:{line_number}:{line}")
                    if len(matches) >= limit:
                        return json.dumps({"matches": matches, "truncated": True})
        except UnicodeDecodeError:
            continue
    return json.dumps({"matches": matches, "truncated": False})


def read_only_tools() -> list:
    return [list_files, read_text_file, search_text]
