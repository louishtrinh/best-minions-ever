"""Install project-local Coconut roles without replacing existing files."""
import argparse
import json
from pathlib import Path
import stat
import sys
import tomllib

SOURCE = Path(__file__).resolve().parents[1]
ROLES = ("bob", "daisuki-chan", "hiram")


def inspect(path, *, directory=False):
    """Reject symlinks (including dangling links), Windows junctions and devices."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError(f"refusing symlink or reparse point: {path}")
    if not (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode):
        raise ValueError(f"unexpected file type: {path}")
    return True


def check_parents(path):
    for parent in reversed(path.parents):
        inspect(parent, directory=True)


def templates(codex_only):
    for name in ROLES:
        relative = Path(".codex", "agents", f"{name}.toml")
        source = SOURCE / relative
        check_parents(source)
        if not inspect(source):
            raise ValueError(f"missing template: {source}")
        raw = source.read_bytes()
        role = tomllib.loads(raw.decode("utf-8"))
        for field in ("name", "description", "developer_instructions"):
            if not isinstance(role.get(field), str) or not role[field].strip():
                raise ValueError(f"invalid {field} in {source}")
        if role["name"] != name:
            raise ValueError(f"role name mismatch in {source}")
        yield relative, raw
        if not codex_only:
            header = (
                f"---\nname: {name}\ndescription: {json.dumps(role['description'], ensure_ascii=False)}\n"
                "tools: Read, Grep, Glob, Write, Edit, Bash\n---\n\n"
            )
            yield Path(".claude", "agents", f"{name}.md"), (
                header + role["developer_instructions"]
            ).encode("utf-8")


def install(target, check, codex_only):
    target = target.expanduser().absolute()
    check_parents(target)
    if not inspect(target, directory=True):
        raise ValueError(f"missing project directory: {target}")

    pending = {}
    for relative, content in templates(codex_only):
        path = target / relative
        check_parents(path)
        if not inspect(path):
            pending[path] = content
        elif path.read_bytes().replace(b"\r\n", b"\n") != content.replace(b"\r\n", b"\n"):
            raise ValueError(f"conflict: {path} differs from template, review manually")

    if check and pending:
        raise ValueError("missing: " + ", ".join(map(str, pending)))
    for path, content in pending.items():
        check_parents(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        check_parents(path)
        with path.open("xb") as stream:
            stream.write(content)
        print(f"created {path}")
    if not pending:
        print("Coconut roles match the templates.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="existing project root")
    parser.add_argument("--check", action="store_true", help="detect missing or modified roles without writing")
    parser.add_argument("--codex-only", action="store_true", help="omit Claude project roles")
    args = parser.parse_args()
    try:
        install(args.target, args.check, args.codex_only)
    except (OSError, ValueError) as error:
        print(f"install_team: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
