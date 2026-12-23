"""Oracle reader. Uses python-oracledb in thin mode, so no Oracle client is needed."""
import re

from . import column, fetch, group, routine, table

LABEL = "Oracle"
PACKAGE = "oracledb"
DRIVER = "oracledb"
PORT = "1521"
DATABASE_LABEL = "Service name"
USER_OPTIONAL = False

# Every schema except the ones Oracle itself maintains.
OWNERS = "(SELECT username FROM all_users WHERE oracle_maintained = 'N')"

TABLES = f"""
SELECT t.owner AS schema_name, t.table_name, m.comments AS description
FROM all_tables t LEFT JOIN all_tab_comments m ON m.owner = t.owner AND m.table_name = t.table_name
WHERE t.owner IN {OWNERS} AND t.nested = 'NO' AND t.secondary = 'N' AND t.dropped = 'NO'"""

VIEWS = f"""
SELECT v.owner AS schema_name, v.view_name AS table_name, v.text AS definition, m.comments AS description
FROM all_views v LEFT JOIN all_tab_comments m ON m.owner = v.owner AND m.table_name = v.view_name
WHERE v.owner IN {OWNERS}"""

MVIEWS = f"""
SELECT v.owner AS schema_name, v.mview_name AS table_name, v.query AS definition, m.comments AS description
FROM all_mviews v LEFT JOIN all_mview_comments m ON m.owner = v.owner AND m.mview_name = v.mview_name
WHERE v.owner IN {OWNERS}"""

COLUMNS = f"""
SELECT c.owner AS schema_name, c.table_name, c.column_name, c.data_type, c.data_length, c.data_precision,
       c.data_scale, c.char_length, c.char_used, c.nullable, c.data_default, c.virtual_column,
       c.identity_column, m.comments AS description
FROM all_tab_cols c
LEFT JOIN all_col_comments m
  ON m.owner = c.owner AND m.table_name = c.table_name AND m.column_name = c.column_name
WHERE c.owner IN {OWNERS} AND c.hidden_column = 'NO'
ORDER BY c.owner, c.table_name, c.column_id"""

CONSTRAINTS = f"""
SELECT owner AS schema_name, table_name, constraint_name, constraint_type, search_condition,
       r_owner, r_constraint_name, delete_rule, index_owner, index_name
FROM all_constraints
WHERE owner IN {OWNERS} AND constraint_type IN ('P', 'U', 'R', 'C')
ORDER BY owner, table_name, DECODE(constraint_type, 'P', 1, 'U', 2, 'R', 3, 4), constraint_name"""

CONSTRAINT_COLUMNS = f"""
SELECT owner AS schema_name, constraint_name, column_name
FROM all_cons_columns WHERE owner IN {OWNERS}
ORDER BY owner, constraint_name, position"""

INDEXES = f"""
SELECT i.table_owner AS schema_name, i.table_name, i.owner AS index_owner, i.index_name, i.uniqueness,
       c.column_name, c.descend, e.column_expression
FROM all_indexes i
JOIN all_ind_columns c ON c.index_owner = i.owner AND c.index_name = i.index_name
LEFT JOIN all_ind_expressions e
  ON e.index_owner = c.index_owner AND e.index_name = c.index_name AND e.column_position = c.column_position
WHERE i.table_owner IN {OWNERS} AND i.index_type <> 'LOB'
ORDER BY i.table_owner, i.table_name, i.index_name, c.column_position"""

PARTITIONS = f"""
SELECT p.owner AS schema_name, p.table_name, p.partitioning_type, p.partition_count, k.column_name
FROM all_part_tables p
JOIN all_part_key_columns k ON k.owner = p.owner AND k.name = p.table_name AND k.object_type = 'TABLE'
WHERE p.owner IN {OWNERS}
ORDER BY p.owner, p.table_name, k.column_position"""

ROUTINES = f"""
SELECT owner AS schema_name, object_name, procedure_name, object_id, subprogram_id
FROM all_procedures
WHERE owner IN {OWNERS}
  AND (object_type IN ('PROCEDURE', 'FUNCTION') OR (object_type = 'PACKAGE' AND procedure_name IS NOT NULL))
ORDER BY owner, object_name, subprogram_id"""

ARGUMENTS = f"""
SELECT object_id, subprogram_id, argument_name, position, data_type, in_out
FROM all_arguments
WHERE owner IN {OWNERS} AND data_level = 0
ORDER BY object_id, subprogram_id, sequence"""


def connect(host, port, database, user, password):
    import oracledb

    connection = oracledb.connect(user=user, password=password, dsn=f"{host}:{port}/{database}")
    connection.cursor().execute("SET TRANSACTION READ ONLY")
    return connection


def column_type(row):
    name = row["data_type"]
    if name in ("CHAR", "VARCHAR2", "NCHAR", "NVARCHAR2"):
        if row["char_used"] == "C":
            unit = "" if name.startswith("N") else " CHAR"
            return f"{name}({row['char_length']}{unit})"
        return f"{name}({row['data_length']})"
    if name == "RAW":
        return f"RAW({row['data_length']})"
    if name == "NUMBER":
        precision, scale = row["data_precision"], row["data_scale"]
        if precision is None:
            return "INTEGER" if scale == 0 else "NUMBER"
        return f"NUMBER({precision},{scale})" if scale else f"NUMBER({precision})"
    return name


def read(connection):
    cursor = connection.cursor()
    tables = {}
    # A materialized view also shows up as a table, so it is read last and replaces that entry.
    for sql, kind in ((TABLES, "table"), (VIEWS, "view"), (MVIEWS, "materialized view")):
        for row in fetch(cursor, sql):
            tables[(row["schema_name"], row["table_name"])] = table(
                row["schema_name"], row["table_name"], kind, row["description"], row.get("definition"))

    for row in fetch(cursor, COLUMNS):
        item = tables.get((row["schema_name"], row["table_name"]))
        if item is None:
            continue
        default = (row["data_default"] or "").strip() or None
        if row["identity_column"] == "YES":
            default = "identity"
        elif row["virtual_column"] == "YES":
            default = f"computed: {default}"
        item["columns"].append(column(row["column_name"], column_type(row), row["nullable"] == "Y",
                                      default, row["description"]))

    members = {key: [row["column_name"] for row in rows] for key, rows in
               group(fetch(cursor, CONSTRAINT_COLUMNS), "schema_name", "constraint_name").items()}
    constraints = fetch(cursor, CONSTRAINTS)
    owner_table = {(row["schema_name"], row["constraint_name"]): row["table_name"] for row in constraints}
    backing_indexes = set()
    for row in constraints:
        item = tables.get((row["schema_name"], row["table_name"]))
        if item is None:
            continue
        names = ", ".join(members.get((row["schema_name"], row["constraint_name"]), []))
        kind = row["constraint_type"]
        if kind == "C":
            condition = (row["search_condition"] or "").strip()
            if re.fullmatch(r'"[^"]+" IS NOT NULL', condition):
                continue  # already shown in the Null column
            text = f"CHECK ({condition})"
        elif kind == "R":
            target = (row["r_owner"], row["r_constraint_name"])
            text = (f"FOREIGN KEY ({names}) REFERENCES {row['r_owner']}.{owner_table.get(target, '?')} "
                    f"({', '.join(members.get(target, []))})")
            if row["delete_rule"] != "NO ACTION":
                text += f" ON DELETE {row['delete_rule']}"
        else:
            text = f"{'PRIMARY KEY' if kind == 'P' else 'UNIQUE'} ({names})"
            backing_indexes.add((row["index_owner"] or row["schema_name"], row["index_name"]))
        item["keys"].append(f"`{row['constraint_name']}`: {text}")

    index_keys = ("schema_name", "table_name", "index_owner", "index_name")
    for (schema, name, owner, index), rows in group(fetch(cursor, INDEXES), *index_keys).items():
        item = tables.get((schema, name))
        if item is None or (owner, index) in backing_indexes:
            continue
        parts = [(row["column_expression"] or row["column_name"]).strip().strip('"')
                 + (" DESC" if row["descend"] == "DESC" else "") for row in rows]
        unique = "UNIQUE " if rows[0]["uniqueness"] == "UNIQUE" else ""
        item["indexes"].append(f"{unique}INDEX {index} ({', '.join(parts)})")

    for key, rows in group(fetch(cursor, PARTITIONS), "schema_name", "table_name").items():
        if key in tables:
            names = ", ".join(row["column_name"] for row in rows)
            count = rows[0]["partition_count"]
            total = "" if count == 1048575 else f", {count} partition(s)"  # 1048575 means interval
            tables[key]["partition"] = f"{rows[0]['partitioning_type']} ({names}){total}"

    arguments = group(fetch(cursor, ARGUMENTS), "object_id", "subprogram_id")
    routines = []
    for row in fetch(cursor, ROUTINES):
        name = row["object_name"]
        if row["procedure_name"]:
            name = f"{name}.{row['procedure_name']}"
        inputs, returns = [], None
        for item in arguments.get((row["object_id"], row["subprogram_id"]), []):
            if item["data_type"] is None:
                continue
            if item["position"] == 0:
                returns = item["data_type"]
            else:
                inputs.append(f"{item['argument_name']} {item['in_out']} {item['data_type']}")
        routines.append(routine(row["schema_name"], name, ", ".join(inputs), returns))

    return {"tables": [tables[key] for key in sorted(tables)], "types": [], "routines": routines}
