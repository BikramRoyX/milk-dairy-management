"""Static check of the checked-in Alembic revision graph."""
import ast
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
VERSIONS_DIR = BACKEND_DIR / "migrations" / "versions"


def revision_values(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in {"revision", "down_revision"}:
                    values[target.id] = ast.literal_eval(node.value)
        if isinstance(node, ast.FunctionDef) and node.name in {"upgrade", "downgrade"}:
            values[node.name] = True
    required = {"revision", "down_revision", "upgrade", "downgrade"}
    if not required <= values.keys():
        raise ValueError(f"{path.name} is missing {sorted(required - values.keys())}")
    return values


def main():
    paths = sorted(path for path in VERSIONS_DIR.glob("*.py") if path.name != "__init__.py")
    if not paths:
        raise SystemExit("No Alembic revision files were found.")
    revisions = {}
    try:
        for path in paths:
            item = revision_values(path)
            revision = item["revision"]
            if not isinstance(revision, str) or revision in revisions:
                raise ValueError(f"duplicate or invalid revision identifier: {revision!r}")
            revisions[revision] = (path, item["down_revision"])
        roots = []
        for revision, (path, parent) in revisions.items():
            if parent is None:
                roots.append(revision)
            else:
                parents = parent if isinstance(parent, tuple) else (parent,)
                missing = [value for value in parents if value not in revisions]
                if missing:
                    raise ValueError(f"{path.name} points to missing parent revisions: {missing}")
        if len(roots) != 1:
            raise ValueError(f"expected one migration root; found {roots}")
        initial = revisions[roots[0]][0].read_text(encoding="utf-8")
        if "empty database" not in initial.lower() or "def downgrade" not in initial:
            raise ValueError("initial baseline must document the empty-database guard and recovery behavior")
    except (OSError, SyntaxError, ValueError) as error:
        raise SystemExit(f"Migration history validation failed: {error}") from error
    print(f"Migration revision graph is valid: {len(revisions)} revision(s), root {roots[0]}.")


if __name__ == "__main__":
    main()
