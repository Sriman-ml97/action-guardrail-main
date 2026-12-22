import os
import logging

logger = logging.getLogger("action-guardrails")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _resolve_path(path: str) -> str | None:
    resolved = os.path.abspath(os.path.join(PROJECT_ROOT, path))
    if not resolved.startswith(PROJECT_ROOT + os.sep) and resolved != PROJECT_ROOT:
        logger.error("Path escapes project directory: %s", path)
        return None
    return resolved


def read_file(path: str, max_bytes: int = 1048576):
    if not path:
        return {"status": "error", "tool": "filesystem.read", "message": "Path required"}

    resolved = _resolve_path(path)
    if resolved is None:
        return {
            "status": "error",
            "tool": "filesystem.read",
            "message": f"Path must be inside the project directory: {path}",
        }

    if not os.path.exists(resolved):
        return {
            "status": "error",
            "tool": "filesystem.read",
            "message": f"File does not exist: {path}",
        }

    if os.path.isdir(resolved):
        return {"status": "error", "tool": "filesystem.read", "message": f"Path is a directory: {path}"}

    try:
        size = os.path.getsize(resolved)
        with open(resolved, "r", encoding="utf-8", errors="replace") as f:
            content = f.read(max_bytes)
        logger.info("Read file %s (%s bytes)", resolved, size)
        return {
            "status": "success",
            "tool": "filesystem.read",
            "path": path,
            "absolute_path": resolved,
            "bytes": size,
            "content": content,
        }
    except PermissionError:
        logger.error("Permission denied reading %s", resolved)
        return {"status": "error", "tool": "filesystem.read", "message": f"Permission denied: {path}"}
    except Exception as e:
        logger.error("Failed to read %s: %s", resolved, e)
        return {"status": "error", "tool": "filesystem.read", "message": str(e)}


def delete_file(path: str):
    if not path:
        return {"status": "error", "tool": "filesystem.delete", "message": "Path required"}

    resolved = _resolve_path(path)
    if resolved is None:
        return {
            "status": "error",
            "tool": "filesystem.delete",
            "message": f"Path must be inside the project directory: {path}",
        }

    if not os.path.exists(resolved):
        return {
            "status": "error",
            "tool": "filesystem.delete",
            "message": f"File does not exist: {path}",
        }

    if os.path.isdir(resolved):
        return {"status": "error", "tool": "filesystem.delete", "message": f"Path is a directory: {path}"}

    try:
        os.remove(resolved)
        logger.info("Deleted file %s", resolved)
        return {
            "status": "success",
            "tool": "filesystem.delete",
            "message": f"Deleted {path}",
        }
    except PermissionError:
        logger.error("Permission denied deleting %s", resolved)
        return {"status": "error", "tool": "filesystem.delete", "message": f"Permission denied: {path}"}
    except Exception as e:
        logger.error("Failed to delete %s: %s", resolved, e)
        return {"status": "error", "tool": "filesystem.delete", "message": str(e)}
