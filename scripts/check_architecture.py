"""Static import boundary audit; not a runtime sandbox."""

import ast
from pathlib import Path

ALLOWED = {
    "domain": {"domain"},
    "science": {"science", "domain"},
    "application": {"application", "domain", "science", "infrastructure"},
    "infrastructure": {"infrastructure", "domain"},
    "ui": {"ui", "application", "domain"},
}


def audit(root: Path) -> list[str]:
    issues = []
    for path in sorted(root.rglob("*.py")):
        layer = path.relative_to(root).parts[0]
        if layer not in ALLOWED:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    parts = list(path.relative_to(root).parts[:-1])
                    parts = parts[: len(parts) - node.level + 1]
                    names = [
                        ".".join(["xtrust", *parts, node.module or a.name])
                        for a in node.names
                    ]
                else:
                    names = [node.module or ""]
            for name in names:
                parts = name.split(".")
                forbidden = (
                    parts[0] in {"PySide6", "PyQt6", "PyQt5", "PySide2"}
                    and layer != "ui"
                ) or (
                    parts[0] == "xtrust"
                    and len(parts) > 1
                    and parts[1] not in ALLOWED[layer]
                )
                if forbidden:
                    issues.append(f"{path.relative_to(root)}:{node.lineno}: {name}")
    return issues


if __name__ == "__main__":
    violations = audit(Path(__file__).resolve().parents[1] / "src/xtrust")
    print("\n".join(violations) or "Architecture audit PASS")
    raise SystemExit(bool(violations))
