"""
Agent Tools - File Read/Write untuk Coding Assistant
Tools yang bisa dipanggil oleh DeepSeek Agent secara otomatis
"""

import os
import json
import shutil
from pathlib import Path
from typing import Optional
from datetime import datetime

# ═══════════════════════════════════════════════════════════════
# WORKSPACE CONFIGURATION
# ═══════════════════════════════════════════════════════════════

# AGENT_WORKSPACE = sandbox directory (default: ./workspace)
# AGENT_TARGET_DIR = project directory to read/write (default: cwd)
WORKSPACE_DIR = Path(os.getenv("AGENT_WORKSPACE", "./workspace"))
WORKSPACE_DIR.mkdir(exist_ok=True)

TARGET_DIR = Path(os.getenv("AGENT_TARGET_DIR", os.getcwd()))

MAX_FILE_SIZE_KB = int(os.getenv("AGENT_MAX_FILE_KB", "100"))
MAX_TOOL_TURNS = int(os.getenv("AGENT_MAX_TURNS", "10"))
ALLOWED_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx",
    ".html", ".css", ".scss",
    ".json", ".yaml", ".yml", ".toml", ".env",
    ".md", ".txt", ".rst",
    ".sh", ".bash",
    ".sql",
    ".go", ".rs", ".java", ".cpp", ".c", ".h",
    ".rb", ".php",
}

# ═══════════════════════════════════════════════════════════════
# TOOL DEFINITIONS (Format untuk DeepSeek Function Calling)
# ═══════════════════════════════════════════════════════════════

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file in the workspace. Use this to understand existing code before making changes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path to file relative to workspace (e.g., 'main.py', 'src/utils.py')"
                    }
                },
                "required": ["filepath"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write or overwrite a file in the workspace. Use this to create new files or save code changes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path to file relative to workspace (e.g., 'main.py', 'src/utils.py')"
                    },
                    "content": {
                        "type": "string",
                        "description": "Complete file content to write"
                    }
                },
                "required": ["filepath", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List all files in the workspace or a specific directory. Use this to understand project structure.",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "Directory to list (relative to workspace). Leave empty for root workspace.",
                        "default": ""
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_directory",
            "description": "Create a new directory in the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "dirpath": {
                        "type": "string",
                        "description": "Directory path to create relative to workspace (e.g., 'src', 'tests/unit')"
                    }
                },
                "required": ["dirpath"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_file",
            "description": "Delete a file from the workspace. Use with caution.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path to file to delete (relative to workspace)"
                    }
                },
                "required": ["filepath"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_in_files",
            "description": "Search for a string or pattern across all files in workspace. Useful for finding where something is defined or used.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Text to search for"
                    },
                    "file_extension": {
                        "type": "string",
                        "description": "Filter by extension (e.g., '.py', '.js'). Empty for all files.",
                        "default": ""
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "append_to_file",
            "description": "Append content to the end of an existing file without overwriting it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path to file relative to workspace"
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to append to the file"
                    }
                },
                "required": ["filepath", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_file_info",
            "description": "Get metadata about a file: size, last modified, line count, etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path to file relative to workspace"
                    }
                },
                "required": ["filepath"]
            }
        }
    },
]

# ═══════════════════════════════════════════════════════════════
# TOOL EXECUTION FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def _safe_path(filepath: str) -> Path:
    """Ensure path stays within target directory (prevent path traversal)"""
    clean = (TARGET_DIR / filepath).resolve()
    target = TARGET_DIR.resolve()
    
    try:
        clean.relative_to(target)
        return clean
    except ValueError:
        raise PermissionError(f"Path traversal blocked: {filepath}")


def read_file(filepath: str) -> dict:
    """Read file contents"""
    try:
        full_path = _safe_path(filepath)
        
        if not full_path.exists():
            return {"success": False, "error": f"File not found: {filepath}"}
        
        if not full_path.is_file():
            return {"success": False, "error": f"Not a file: {filepath}"}
        
        # Check extension (allow files without extension like Dockerfile, Makefile)
        ext = full_path.suffix.lower()
        if ext and ext not in ALLOWED_EXTENSIONS:
            return {"success": False, "error": f"File type not allowed: {full_path.suffix}"}
        
        # Check file size
        size_kb = full_path.stat().st_size / 1024
        if size_kb > MAX_FILE_SIZE_KB:
            return {
                "success": False,
                "error": f"File too large ({size_kb:.1f}KB). Max: {MAX_FILE_SIZE_KB}KB"
            }
        
        content = full_path.read_text(encoding="utf-8", errors="replace")
        lines = content.split("\n")
        
        return {
            "success": True,
            "filepath": filepath,
            "content": content,
            "lines": len(lines),
            "size_kb": round(size_kb, 2),
        }
    
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def write_file(filepath: str, content: str) -> dict:
    """Write content to file"""
    try:
        full_path = _safe_path(filepath)
        
        # Check extension (allow files without extension like Dockerfile, Makefile)
        ext = full_path.suffix.lower()
        if ext and ext not in ALLOWED_EXTENSIONS:
            return {"success": False, "error": f"File type not allowed: {full_path.suffix}"}
        
        # Create parent directories if needed
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Backup if file exists
        was_existing = full_path.exists()
        if was_existing:
            backup_dir = WORKSPACE_DIR / "backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            backup_path = backup_dir / f"{filepath.replace('/', '_')}.bak"
            shutil.copy2(full_path, backup_path)
        
        # Write file
        full_path.write_text(content, encoding="utf-8")
        
        lines = len(content.split("\n"))
        size_kb = full_path.stat().st_size / 1024
        
        return {
            "success": True,
            "filepath": filepath,
            "action": "updated" if was_existing else "created",
            "lines": lines,
            "size_kb": round(size_kb, 2),
        }
    
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def list_files(directory: str = "") -> dict:
    """List files in target directory"""
    try:
        target = TARGET_DIR / directory if directory else TARGET_DIR
        
        if not target.exists():
            return {"success": False, "error": f"Directory not found: {directory}"}
        if not target.is_dir():
            return {"success": False, "error": f"Not a directory: {directory}"}
        
        files = []
        dirs = []
        
        for item in sorted(target.iterdir()):
            if item.name.startswith(".") or item.name.endswith(".bak"):
                continue
            
            if item.is_file():
                size_kb = item.stat().st_size / 1024
                files.append({
                    "name": item.name,
                    "path": str(item.relative_to(TARGET_DIR)),
                    "size_kb": round(size_kb, 2),
                    "extension": item.suffix,
                })
            elif item.is_dir():
                dirs.append({
                    "name": item.name,
                    "path": str(item.relative_to(TARGET_DIR)),
                })
        
        return {
            "success": True,
            "directory": directory or "project root",
            "directories": dirs,
            "files": files,
            "total_files": len(files),
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


def create_directory(dirpath: str) -> dict:
    """Create directory"""
    try:
        full_path = _safe_path(dirpath)
        full_path.mkdir(parents=True, exist_ok=True)
        
        return {
            "success": True,
            "dirpath": dirpath,
            "message": f"Directory created: {dirpath}",
        }
    
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def delete_file(filepath: str) -> dict:
    """Delete a file (creates backup first)"""
    try:
        full_path = _safe_path(filepath)
        
        if not full_path.exists():
            return {"success": False, "error": f"File not found: {filepath}"}
        
        # Create backup before deleting
        backup_dir = WORKSPACE_DIR / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        backup_path = backup_dir / f"{filepath.replace('/', '_')}.deleted"
        shutil.copy2(full_path, backup_path)
        
        full_path.unlink()
        
        return {
            "success": True,
            "filepath": filepath,
            "message": f"File deleted (backup saved as {backup_path.name})",
        }
    
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def search_in_files(query: str, file_extension: str = "") -> dict:
    """Search for text across files in target directory"""
    try:
        results = []
        
        for file_path in TARGET_DIR.rglob("*"):
            if not file_path.is_file():
                continue
            if any(part.startswith(".") for part in file_path.parts):
                continue
            if file_path.suffix in (".bak", ".deleted"):
                continue
            
            if file_extension and file_path.suffix.lower() != file_extension.lower():
                continue
            if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
                continue
            
            try:
                content = file_path.read_text(encoding="utf-8", errors="replace")
                lines = content.split("\n")
                
                matches = []
                for i, line in enumerate(lines, 1):
                    if query.lower() in line.lower():
                        matches.append({
                            "line": i,
                            "content": line.strip(),
                        })
                
                if matches:
                    results.append({
                        "file": str(file_path.relative_to(TARGET_DIR)),
                        "matches": matches,
                        "match_count": len(matches),
                    })
            
            except Exception:
                continue
        
        return {
            "success": True,
            "query": query,
            "results": results,
            "total_matches": sum(r["match_count"] for r in results),
            "files_with_matches": len(results),
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


def append_to_file(filepath: str, content: str) -> dict:
    """Append content to file"""
    try:
        full_path = _safe_path(filepath)
        
        if not full_path.exists():
            return {"success": False, "error": f"File not found: {filepath}. Use write_file to create it first."}
        
        with open(full_path, "a", encoding="utf-8") as f:
            f.write(content + "\n")
        
        lines = len(full_path.read_text().split("\n"))
        
        return {
            "success": True,
            "filepath": filepath,
            "message": "Content appended",
            "total_lines": lines,
        }
    
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_file_info(filepath: str) -> dict:
    """Get file metadata"""
    try:
        full_path = _safe_path(filepath)
        
        if not full_path.exists():
            return {"success": False, "error": f"File not found: {filepath}"}
        
        stat = full_path.stat()
        content = full_path.read_text(encoding="utf-8", errors="replace")
        lines = content.split("\n")
        
        return {
            "success": True,
            "filepath": filepath,
            "size_kb": round(stat.st_size / 1024, 2),
            "lines": len(lines),
            "extension": full_path.suffix,
            "last_modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            "encoding": "utf-8",
        }
    
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


# ═══════════════════════════════════════════════════════════════
# TOOL DISPATCHER
# ═══════════════════════════════════════════════════════════════

TOOL_FUNCTIONS = {
    "read_file": read_file,
    "write_file": write_file,
    "list_files": list_files,
    "create_directory": create_directory,
    "delete_file": delete_file,
    "search_in_files": search_in_files,
    "append_to_file": append_to_file,
    "get_file_info": get_file_info,
}


def execute_tool(tool_name: str, tool_args: dict) -> str:
    """Execute a tool and return result as JSON string"""
    if tool_name not in TOOL_FUNCTIONS:
        result = {"success": False, "error": f"Unknown tool: {tool_name}"}
    else:
        try:
            result = TOOL_FUNCTIONS[tool_name](**tool_args)
        except TypeError as e:
            result = {"success": False, "error": f"Invalid arguments: {str(e)}"}
        except Exception as e:
            result = {"success": False, "error": str(e)}
    
    return json.dumps(result, indent=2, ensure_ascii=False)