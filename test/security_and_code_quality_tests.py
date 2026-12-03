import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "node_modules", "dist", "build", "test"}


def _iter_files(suffixes):
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(ROOT).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        if path.suffix in suffixes:
            yield path


def test_no_invalid_json_files():
    """Verify all JSON files parse cleanly."""
    errors = []
    for path in _iter_files({".json"}):
        try:
            json.loads(path.read_text(encoding="utf-8", errors="replace"))
        except json.JSONDecodeError as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")
    assert not errors, f"Invalid JSON files: {errors}"


def test_no_committed_env_files():
    """Disallow committed .env files (except .env.example)."""
    hits = []
    for path in sorted(ROOT.rglob(".env*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(ROOT).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        if path.name != ".env.example":
            hits.append(str(path.relative_to(ROOT)))
    assert not hits, f"Committed .env files found: {hits}"


def test_no_hardcoded_aws_access_keys():
    """Disallow hardcoded AWS access key IDs."""
    pattern = re.compile(r"AKIA[0-9A-Z]{16}")
    hits = [
        str(p.relative_to(ROOT))
        for p in _iter_files({".js", ".jsx", ".ts", ".tsx", ".cjs", ".mjs", ".json"})
        if pattern.search(p.read_text(encoding="utf-8", errors="replace"))
    ]
    assert not hits, f"Hardcoded AWS access keys found in: {hits}"


def test_no_hardcoded_private_keys():
    """Disallow hardcoded private key blocks."""
    pattern = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")
    hits = [
        str(p.relative_to(ROOT))
        for p in _iter_files({".js", ".jsx", ".ts", ".tsx", ".cjs", ".mjs", ".json"})
        if pattern.search(p.read_text(encoding="utf-8", errors="replace"))
    ]
    assert not hits, f"Hardcoded private keys found in: {hits}"


def test_no_eval_calls():
    """Disallow dynamic eval() calls in JS/TS files."""
    pattern = re.compile(r"\beval\s*\(")
    hits = [
        str(p.relative_to(ROOT))
        for p in _iter_files({".js", ".jsx", ".ts", ".tsx", ".cjs", ".mjs"})
        if pattern.search(p.read_text(encoding="utf-8", errors="replace"))
    ]
    assert not hits, f"eval() calls found in: {hits}"


def test_no_child_process_exec():
    """Disallow shell command execution via child_process.exec()."""
    pattern = re.compile(r"\bchild_process\b.*\bexec\s*\(")
    hits = [
        str(p.relative_to(ROOT))
        for p in _iter_files({".js", ".jsx", ".ts", ".tsx", ".cjs", ".mjs"})
        if pattern.search(p.read_text(encoding="utf-8", errors="replace"))
    ]
    assert not hits, f"child_process.exec() found in: {hits}"
