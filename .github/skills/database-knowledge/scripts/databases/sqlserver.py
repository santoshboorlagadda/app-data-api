"""SQL Server and Azure SQL reader. Uses Microsoft's mssql-python (Python 3.10 or later)."""
import os

from . import column, fetch, group, routine, table

LABEL = "SQL Server"
PACKAGE = "mssql-python"
DRIVER = "mssql_python"
PORT = "1433"
DATABASE_LABEL = "Database"
USER_OPTIONAL = True  # an empty user means Windows sign-in

TABLES = """
SELECT o.object_id, s.name AS schema_name, o.name AS table_name,
       CASE o.type WHEN 'U' THEN 'table' ELSE 'view' END AS kind,
       CAST(ep.value AS nvarchar(4000)) AS description, m.definition
FROM sys.objects o
JOIN sys.schemas s ON s.schema_id = o.schema_id
LEFT JOIN sys.extended_properties ep
  ON ep.class = 1 AND ep.major_id = o.object_id AND ep.minor_id = 0 AND ep.name = 'MS_Description'
LEFT JOIN sys.sql_modules m ON m.object_id = o.object_id
WHERE o.type IN ('U', 'V') AND o.is_ms_shipped = 0
ORDER BY s.name, o.name"""

COLUMNS = """
SELECT c.object_id, c.name AS column_name, TYPE_NAME(c.user_type_id) AS type_name, c.max_length,
       c.[precision] AS digits, c.scale, c.is_nullable, c.is_identity, k.definition AS computed,
       d.definition AS default_value, CAST(ep.value AS nvarchar(4000)) AS description
FROM sys.columns c
JOIN sys.objects o ON o.object_id = c.object_id
LEFT JOIN sys.computed_columns k ON k.object_id = c.object_id AND k.column_id = c.column_id
LEFT JOIN sys.default_constraints d ON d.parent_object_id = c.object_id AND d.parent_column_id = c.column_id
LEFT JOIN sys.extended_properties ep
  ON ep.class = 1 AND ep.major_id = c.object_id AND ep.minor_id = c.column_id AND ep.name = 'MS_Description'
WHERE o.type IN ('U', 'V') AND o.is_ms_shipped = 0
ORDER BY c.object_id, c.column_id"""

INDEXES = """
SELECT i.object_id, i.index_id, i.name AS index_name, i.is_primary_key, i.is_unique_constraint, i.is_unique,
       i.type_desc, i.filter_definition, c.name AS column_name, ic.is_descending_key, ic.is_included_column
FROM sys.indexes i
JOIN sys.objects o ON o.object_id = i.object_id
JOIN sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id
JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
WHERE o.type IN ('U', 'V') AND o.is_ms_shipped = 0 AND i.type > 0 AND i.is_hypothetical = 0
  AND (ic.key_ordinal > 0 OR ic.is_included_column = 1)
ORDER BY i.object_id, i.index_id, ic.key_ordinal, ic.index_column_id"""

FOREIGN_KEYS = """
SELECT f.parent_object_id AS object_id, f.name AS constraint_name, p.name AS column_name,
       s.name AS ref_schema, t.name AS ref_table, r.name AS ref_column,
       f.delete_referential_action_desc AS on_delete
FROM sys.foreign_keys f
JOIN sys.foreign_key_columns k ON k.constraint_object_id = f.object_id
JOIN sys.columns p ON p.object_id = k.parent_object_id AND p.column_id = k.parent_column_id
JOIN sys.objects t ON t.object_id = k.referenced_object_id
JOIN sys.schemas s ON s.schema_id = t.schema_id
JOIN sys.columns r ON r.object_id = k.referenced_object_id AND r.column_id = k.referenced_column_id
ORDER BY f.parent_object_id, f.name, k.constraint_column_id"""

CHECKS = """
SELECT parent_object_id AS object_id, name AS constraint_name, definition
FROM sys.check_constraints ORDER BY parent_object_id, name"""

TRIGGERS = """
SELECT parent_id AS object_id, name AS trigger_name
FROM sys.triggers WHERE parent_class = 1 AND is_ms_shipped = 0 ORDER BY parent_id, name"""

PARTITIONS = """
SELECT i.object_id, f.name AS function_name, c.name AS column_name, f.fanout
FROM sys.indexes i
JOIN sys.partition_schemes ps ON ps.data_space_id = i.data_space_id
JOIN sys.partition_functions f ON f.function_id = ps.function_id
JOIN sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id AND ic.partition_ordinal = 1
JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
WHERE i.index_id IN (0, 1)"""

ROUTINES = """
SELECT o.object_id, s.name AS schema_name, o.name AS routine_name, o.type AS kind,
       CAST(ep.value AS nvarchar(4000)) AS description
FROM sys.objects o
JOIN sys.schemas s ON s.schema_id = o.schema_id
LEFT JOIN sys.extended_properties ep
  ON ep.class = 1 AND ep.major_id = o.object_id AND ep.minor_id = 0 AND ep.name = 'MS_Description'
WHERE o.type IN ('P', 'PC', 'FN', 'FS', 'IF', 'TF', 'FT') AND o.is_ms_shipped = 0
ORDER BY s.name, o.name"""

PARAMETERS = """
SELECT p.object_id, p.parameter_id, p.name AS parameter_name, TYPE_NAME(p.user_type_id) AS type_name,
       p.max_length, p.[precision] AS digits, p.scale, p.is_output
FROM sys.parameters p JOIN sys.objects o ON o.object_id = p.object_id
WHERE o.is_ms_shipped = 0
ORDER BY p.object_id, p.parameter_id"""


def quote(value):
    """Keep a ';' or '}' in a value from changing the connection string."""
    return "{" + value.replace("}", "}}") + "}"


def connect(host, port, database, user, password):
    from mssql_python import connect as open_connection

    if ";" in host:
        raise ValueError("The host must not contain ';'.")
    server = host if "\\" in host or "," in host else f"{host},{port}"
    trust = "yes" if os.environ.get("DB_TRUST_SERVER_CERTIFICATE", "").lower() == "yes" else "no"
    parts = [f"Server={server}", f"Database={quote(database)}", "Encrypt=yes", f"TrustServerCertificate={trust}"]
    parts += [f"UID={quote(user)}", f"PWD={quote(password)}"] if user else ["Trusted_Connection=yes"]
    return open_connection(";".join(parts) + ";")


def type_text(row):
    name, length = row["type_name"], row["max_length"]
    if name in ("char", "varchar", "binary", "varbinary", "nchar", "nvarchar"):
        if length == -1:
            return f"{name}(max)"
        return f"{name}({length // 2 if name.startswith('n') else length})"
    if name in ("decimal", "numeric"):
        return f"{name}({row['digits']},{row['scale']})"
    if name in ("datetime2", "datetimeoffset", "time"):
        return f"{name}({row['scale']})"
    return name


def add_indexes(tables, rows):
    for (object_id, _), members in group(rows, "object_id", "index_id").items():
        item, first = tables.get(object_id), members[0]
        if item is None:
            continue
        keys = [row["column_name"] + (" DESC" if row["is_descending_key"] else "")
                for row in members if not row["is_included_column"]]
        included = [row["column_name"] for row in members if row["is_included_column"]]
        if first["is_primary_key"] or first["is_unique_constraint"]:
            label = "PRIMARY KEY" if first["is_primary_key"] else "UNIQUE"
            item["keys"].append(f"`{first['index_name']}`: {label} ({', '.join(keys)})")
            continue
        unique = "UNIQUE " if first["is_unique"] else ""
        text = f"{unique}{first['type_desc']} INDEX {first['index_name']} ({', '.join(keys or included)})"
        if keys and included:
            text += f" INCLUDE ({', '.join(included)})"
        if first["filter_definition"]:
            text += f" WHERE {first['filter_definition']}"
        item["indexes"].append(text)


def read(connection):
    cursor = connection.cursor()
    tables = {}
    for row in fetch(cursor, TABLES):
        tables[row["object_id"]] = table(row["schema_name"], row["table_name"], row["kind"],
                                         row["description"], row["definition"])

    for row in fetch(cursor, COLUMNS):
        item = tables.get(row["object_id"])
        if item is None:
            continue
        default = row["default_value"]
        if row["is_identity"]:
            default = "identity"
        elif row["computed"]:
            default = f"computed: {row['computed']}"
        item["columns"].append(column(row["column_name"], type_text(row), bool(row["is_nullable"]),
                                      default, row["description"]))

    add_indexes(tables, fetch(cursor, INDEXES))

    for (object_id, name), rows in group(fetch(cursor, FOREIGN_KEYS), "object_id", "constraint_name").items():
        if object_id in tables:
            first = rows[0]
            text = (f"`{name}`: FOREIGN KEY ({', '.join(row['column_name'] for row in rows)}) "
                    f"REFERENCES {first['ref_schema']}.{first['ref_table']} "
                    f"({', '.join(row['ref_column'] for row in rows)})")
            if first["on_delete"] != "NO_ACTION":
                text += f" ON DELETE {first['on_delete'].replace('_', ' ')}"
            tables[object_id]["keys"].append(text)

    for row in fetch(cursor, CHECKS):
        if row["object_id"] in tables:
            tables[row["object_id"]]["keys"].append(f"`{row['constraint_name']}`: CHECK {row['definition']}")
    for row in fetch(cursor, TRIGGERS):
        if row["object_id"] in tables:
            tables[row["object_id"]]["triggers"].append(f"-- trigger {row['trigger_name']}")
    for row in fetch(cursor, PARTITIONS):
        if row["object_id"] in tables:
            tables[row["object_id"]]["partition"] = (
                f"{row['column_name']} (function {row['function_name']}), {row['fanout']} partition(s)")

    parameters = group(fetch(cursor, PARAMETERS), "object_id")
    routines = []
    for row in fetch(cursor, ROUTINES):
        inputs, returns = [], None
        for item in parameters.get((row["object_id"],), []):
            if item["parameter_id"] == 0:
                returns = type_text(item)
            else:
                output = " OUTPUT" if item["is_output"] else ""
                inputs.append(f"{item['parameter_name']} {type_text(item)}{output}")
        if row["kind"].strip() in ("IF", "TF", "FT"):
            returns = "table"
        routines.append(routine(row["schema_name"], row["routine_name"], ", ".join(inputs),
                                returns, row["description"]))

    return {"tables": list(tables.values()), "types": [], "routines": routines}
