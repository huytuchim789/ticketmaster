"""Enforce the Clean Architecture dependency matrix.

Checks every source file under domain/, application/, infrastructure/,
interfaces/ and main.py, resolving first-party imports with the `ast` module
so no third-party packages are needed.

Rules (a layer may never import a forbidden layer):
    domain/         -> no application, infrastructure, interfaces
    application/    -> no infrastructure, interfaces
    infrastructure/ -> no interfaces, main
    interfaces/     -> (outer adapter / composition root, free to import all)
    main.py         -> (entry point, free to import all)

Run:  uv run poe arch-check  (i.e. `python scripts/check_architecture.py`)
Exit code is non-zero when any forbidden edge is found.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent

LAYERS = ("domain", "application", "infrastructure", "interfaces")

# Layer -> the first-party roots it may NOT import.
FORBIDDEN: dict[str, set[str]] = {
    "domain": {"application", "infrastructure", "interfaces"},
    "application": {"infrastructure", "interfaces"},
    "infrastructure": {"interfaces", "main"},
    "interfaces": set(),
}


def layer_of(module: str) -> str | None:
    """Return the first-party layer a module belongs to, if any."""
    top = module.split(".", 1)[0]
    return top if top in LAYERS else None


def iter_source_files() -> list[Path]:
    files: list[Path] = []
    for layer in LAYERS:
        files.extend((BACKEND_ROOT / layer).rglob("*.py"))
    files.append(BACKEND_ROOT / "main.py")
    return [f for f in files if "__pycache__" not in f.parts]


def imported_modules(path: Path) -> set[str]:
    """Collect the first-party modules imported (directly) by a file."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                modules.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.add(node.module)
    return {m for m in modules if layer_of(m) is not None}


def main() -> int:
    violations: list[tuple[str, str]] = []
    for path in iter_source_files():
        if path.name == "main.py":
            continue  # entry point may import anything
        layer = path.relative_to(BACKEND_ROOT).parts[0]
        forbidden = FORBIDDEN[layer]
        for module in sorted(imported_modules(path)):
            imported_layer = layer_of(module)
            if imported_layer in forbidden:
                rel = path.relative_to(BACKEND_ROOT)
                violations.append((str(rel), module))

    if not violations:
        print("Architecture check: OK (no forbidden imports)")
        return 0

    print("Architecture check: FAILED")
    for source, module in sorted(violations):
        print(f"  {source} -> {module}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
