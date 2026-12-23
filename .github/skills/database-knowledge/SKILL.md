---
name: database-knowledge
description: Export the structure of an application's database (PostgreSQL, Oracle or SQL Server) to knowledge files, so code uses real table and column names. Use when asked to build or refresh database knowledge.
argument-hint: "postgres, oracle or sqlserver"
---

# Build database knowledge

All database access goes through the [export script](./scripts/database_export.py). It reads structure only, never table rows.

## 1. Find the database type
Look in the code (packages and connection settings) and confirm with the developer. An application can use more than one; export each. Do not repeat any password you come across.

| Type | Driver to install |
|---|---|
| postgres | `pip install "psycopg[binary]"` |
| oracle | `pip install oracledb` |
| sqlserver | `pip install mssql-python` (Python 3.10+) |

## 2. Developer runs the export
Ask the developer to run this in their own terminal, from the repository root:

`python <this skill's folder>/scripts/database_export.py --type <type>`

It asks for host, port, database, user and password. Never ask for the password in chat, and never put it in a command or a file. Suggest a read-only account on a non-production database.

Options: `--schema <name>` (repeat for more), `--name <folder name>`.

## 3. Use the result
Read `docs/knowledge/database/<name>/index.md`, then only the table files you need. Then:

- In `docs/knowledge/data.md`, describe how the code builds its queries and link to the table files.
- List any table or column used in the code that is missing from the database.
- Never hand-edit the generated files. Run the export again to refresh them.
- Do not commit these files to a public repository.

## If it cannot connect
Check the VPN and the port. For SQL Server with an internal certificate, the developer can set `DB_TRUST_SERVER_CERTIFICATE=yes`. For PostgreSQL without TLS, set `PGSSLMODE=prefer`.
