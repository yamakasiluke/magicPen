import subprocess
import tempfile
from pathlib import Path

from langchain_core.tools import tool
from langgraph.types import interrupt


def _resolve_target(root: str, relative_path: str) -> Path:
    root_path = Path(root).expanduser().resolve()
    target = (root_path / relative_path).resolve()
    if not target.is_relative_to(root_path):
        raise ValueError("Target path must stay inside the repository root.")
    return target


@tool
def write_text_file(root: str, path: str, content: str, require_approval: bool = True) -> str:
    """Write a UTF-8 text file after optional human approval."""
    target = _resolve_target(root, path)
    if require_approval:
        decision = interrupt(
            {
                "kind": "approval",
                "action": "write_text_file",
                "path": str(target),
                "message": "Approve writing this file?",
            }
        )
        approved = decision.get("approved", False) if isinstance(decision, dict) else bool(decision)
        if not approved:
            return "Write cancelled by user."
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Wrote {target}"


@tool
def apply_unified_patch(root: str, patch: str, require_approval: bool = True) -> str:
    """Apply a unified diff with git apply after optional human approval."""
    root_path = Path(root).expanduser().resolve()
    if require_approval:
        decision = interrupt(
            {
                "kind": "approval",
                "action": "apply_unified_patch",
                "root": str(root_path),
                "patch": patch,
                "message": "Approve applying this patch?",
            }
        )
        approved = decision.get("approved", False) if isinstance(decision, dict) else bool(decision)
        if not approved:
            return "Patch cancelled by user."

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as patch_file:
        patch_file.write(patch)
        patch_path = Path(patch_file.name)
    try:
        completed = subprocess.run(
            ["git", "apply", "--whitespace=nowarn", str(patch_path)],
            cwd=root_path,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    finally:
        patch_path.unlink(missing_ok=True)

    if completed.returncode != 0:
        return completed.stderr.strip() or "Patch failed."
    return "Patch applied."
