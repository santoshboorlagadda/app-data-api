#!/usr/bin/env python3
"""Export a database's structure to Markdown. No table rows are read.

Run from the repository root, in your own terminal:
  python database_export.py --type postgres|oracle|sqlserver [--schema NAME ...]
It asks for whatever is not given: host, port, database, user and password.
The password is only typed at the hidden prompt. It is never saved.

Drivers (install the one you need):
  pip install "psycopg[binary]"    pip install oracledb    pip install mssql-python
"""
import argparse
import getpass
import importlib
import importlib.util
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

TYPES = ("postgres", "oracle", "sqlserver")
# Passwords inside connection strings or URLs found in view definitions or comments
SECRET = re.compile(r"""((?:password|pwd)=)[^\s;'"]+|(://[^/\s:@]+:)[^/\s@\[]+(?=@)""", re.IGNORECASE)


class Failure(Exception):
    """A problem to show the developer without a stack trace."""


# ---------------------------------------------------------------- Markdown


def one_line(value):
    return " ".join(str("" if value is None else value).split())


def cell(value):
    return one_line(value).replace("|", "\\|")


def quoted(value):
    return json.dumps(value or "", ensure_ascii=False)


def file_name(name, taken):
    """A safe file name, unique even where the file system ignores letter case."""
    base = re.sub(r"[^\w-]+", "-", name).strip("-") or "object"
    if re.fullmatch(r"(?i)con|prn|aux|nul|com\d|lpt\d", base):
        base += "-object"
    candidate, number = base, 2
    while candidate.lower() in taken:
        candidate, number = f"{base}-{number}", number + 1
    taken.add(candidate.lower())
    return candidate


def front_matter(kind, title, description=""):
    lines = ["---", f"type: {kind}", f"title: {quoted(title)}"]
    if description:
        lines.append(f"description: {quoted(one_line(description))}")
    return "\n".join(lines + ["---", ""])


def table_document(label, item):
    title = f"{item['schema']}.{item['name']}"
    lines = [front_matter(f"{label} {item['kind'].title()}", title, item["comment"]), f"# {title}", ""]
    if item["comment"]:
        lines += [item["comment"], ""]
    if item["partition"]:
        lines += [f"Partitioned by {item['partition']}.", ""]

    lines += ["| Column | Type | Null | Default | Description |", "|---|---|---|---|---|"]
    for column in item["columns"]:
        values = (column["name"], column["type"], "yes" if column["nullable"] else "no",
                  column["default"], column["comment"])
        lines.append("| " + " | ".join(cell(value) for value in values) + " |")

    for heading, key in (("Keys and constraints", "keys"), ("Row-level security", "policies")):
        if item[key]:
            lines += ["", f"## {heading}", ""] + [f"- {one_line(text)}" for text in item[key]]
    for heading, key in (("Indexes", "indexes"), ("Triggers", "triggers")):
        if item[key]:
            lines += ["", f"## {heading}", "", "```sql"] + item[key] + ["```"]
    if item["definition"]:
        lines += ["", "## Definition", "", "```sql", item["definition"].strip(), "```"]
    return "\n".join(lines) + "\n"


def build(label, database, data):
    """Return {relative file name: Markdown}."""
    documents, rows, folders, taken_folders, taken_files = {}, {}, {}, set(), {}
    for item in data["tables"]:
        schema = item["schema"]
        if schema not in folders:
            folders[schema] = file_name(schema, taken_folders)
        folder = folders[schema]
        path = f"{folder}/{file_name(item['name'], taken_files.setdefault(folder, set()))}.md"
        documents[path] = table_document(label, item)
        rows.setdefault(schema, []).append(
            f"| [{cell(item['name'])}]({path}) | {item['kind']} | {cell(item['comment'])} |")

    index = [front_matter(f"{label} Database", database), f"# Database: {database} ({label})", "",
             "Generated from the live database. Do not edit; run database_export.py again.", ""]
    for schema, lines in rows.items():
        index += [f"## {schema}", "", "| Name | Kind | Description |", "|---|---|---|"] + lines + [""]

    if data["types"]:
        lines = [front_matter(f"{label} Types", "Enum types"), "# Enum types", ""]
        lines += [f"- `{item['schema']}.{item['name']}`: {', '.join(repr(v) for v in item['labels'])}"
                  for item in data["types"]]
        documents["types.md"] = "\n".join(lines) + "\n"
        index.append("- [Enum types](types.md)")

    if data["routines"]:
        lines = [front_matter(f"{label} Routines", "Functions and procedures"), "# Functions and procedures", ""]
        for item in data["routines"]:
            result = f" returns {one_line(item['returns'])}" if item["returns"] else ""
            note = f" - {one_line(item['comment'])}" if item["comment"] else ""
            lines.append(f"- `{item['schema']}.{item['name']}({one_line(item['arguments'])})`{result}{note}")
        documents["routines.md"] = "\n".join(lines) + "\n"
        index.append("- [Functions and procedures](routines.md)")

    documents["index.md"] = "\n".join(index).rstrip() + "\n"
    return {name: SECRET.sub(lambda m: (m.group(1) or m.group(2)) + "[REDACTED]", text)
            for name, text in documents.items()}


# ---------------------------------------------------------------- Files


def save(folder, documents):
    """Replace only the files the last export wrote, and report what changed."""
    manifest = folder / "manifest.json"
    previous = json.loads(manifest.read_text(encoding="utf-8"))["files"] if manifest.is_file() else []
    old = {name: (folder / name).read_text(encoding="utf-8") for name in previous if (folder / name).is_file()}
    root = folder.resolve()
    for name in old:
        target = (folder / name).resolve()
        if root in target.parents:
            target.unlink()
    for directory in sorted(folder.rglob("*"), reverse=True):
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()

    folder.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({"files": list(documents)}, indent=2), encoding="utf-8")
    for name, text in documents.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    if old:
        changes = [f"  new: {n}" for n in documents if n not in old and n != "index.md"]
        changes += [f"  changed: {n}" for n in documents if n in old and documents[n] != old[n] and n != "index.md"]
        changes += [f"  removed: {n}" for n in old if n not in documents]
        print("\n".join(["Changes since the last export:"] + changes) if changes else "No changes since last export.")


# ---------------------------------------------------------------- Command


def ask(label, value=None, default="", hidden=False, optional=False):
    if value is not None:
        return value
    if not sys.stdin.isatty():
        if default or optional:
            return default
        raise Failure("Run this in your own terminal so it can ask for the connection details.")
    prompt = f"{label} [{default}]: " if default else f"{label}: "
    entered = getpass.getpass(prompt) if hidden else input(prompt).strip()
    if not entered and not default and not optional:
        raise Failure(f"{label} is required.")
    return entered or default


def export(args):
    kind = args.type or ask(f"Database type ({', '.join(TYPES)})").lower()
    if kind not in TYPES:
        raise Failure(f"Unknown database type '{kind}'. Use one of: {', '.join(TYPES)}.")
    adapter = importlib.import_module(f"databases.{kind}")
    install = f'Install the driver first: pip install "{adapter.PACKAGE}"'
    if importlib.util.find_spec(adapter.DRIVER) is None:
        raise Failure(install)
    host = ask("Host", args.host)
    port = ask("Port", args.port, adapter.PORT)
    database = ask(adapter.DATABASE_LABEL, args.database)
    label = "User (empty for Windows sign-in)" if adapter.USER_OPTIONAL else "User"
    user = ask(label, args.user, optional=adapter.USER_OPTIONAL)

    folder = Path(args.out) / file_name(args.name or database, set())
    if folder.is_dir() and any(folder.iterdir()) and not (folder / "manifest.json").is_file():
        raise Failure(f"{folder.as_posix()} has files this script did not create. Use another --name or --out.")
    password = ask("Password", hidden=True) if user else ""

    def safe(error):
        text = str(error).strip()
        return text.replace(password, "***") if password else text

    try:
        connection = adapter.connect(host, port, database, user, password)
    except ImportError as error:
        raise Failure(f"{install}\n({safe(error)})") from None
    except Exception as error:  # each driver has its own error classes
        raise Failure(f"Could not connect: {safe(error)}\n"
                      "Check the host, port, database, user, password and VPN.") from None
    try:
        data = adapter.read(connection)
    except Exception as error:
        raise Failure(f"Could not read the structure: {safe(error)}") from None
    finally:
        connection.close()

    if args.schema:
        wanted = {name.lower() for name in args.schema}
        data = {key: [item for item in items if item["schema"].lower() in wanted] for key, items in data.items()}
    if not data["tables"]:
        raise Failure("No tables or views found. Check the schema name and the user's access. Nothing was changed.")

    save(folder, build(adapter.LABEL, database, data))
    print(f"Exported {len(data['tables'])} tables and views to {folder.as_posix()}")
    print(f"Start with {(folder / 'index.md').as_posix()}")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Export database structure (no rows) to Markdown.")
    parser.add_argument("--type", choices=TYPES)
    parser.add_argument("--host")
    parser.add_argument("--port")
    parser.add_argument("--database", help="database name (Oracle: service name)")
    parser.add_argument("--user")
    parser.add_argument("--schema", action="append", help="limit to this schema (repeat for more)")
    parser.add_argument("--name", help="output folder name (default: the database name)")
    parser.add_argument("--out", default="docs/knowledge/database")
    try:
        export(parser.parse_args())
    except Failure as error:
        sys.exit(str(error))
    except KeyboardInterrupt:
        sys.exit("Stopped.")


if __name__ == "__main__":
    main()
