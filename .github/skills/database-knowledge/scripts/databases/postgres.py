"""PostgreSQL reader. Uses psycopg 3."""
import os

from . import column, fetch, group, routine, table

LABEL = "PostgreSQL"
PACKAGE = "psycopg[binary]"
DRIVER = "psycopg"
PORT = "5432"
DATABASE_LABEL = "Database"
USER_OPTIONAL = False

KINDS = {"r": "table", "p": "partitioned table", "v": "view", "m": "materialized view", "f": "foreign table"}

SCHEMAS = """
SELECT nspname AS name FROM pg_namespace
WHERE left(nspname, 3) <> 'pg_' AND nspname <> 'information_schema'
  AND has_schema_privilege(oid, 'USAGE')
ORDER BY nspname"""

RELATIONS = """
SELECT c.oid, n.nspname AS schema, c.relname AS name, c.relkind AS kind, c.relrowsecurity AS row_security,
       obj_description(c.oid, 'pg_class') AS comment,
       CASE WHEN c.relkind = 'p' THEN pg_get_partkeydef(c.oid) END AS partition_key,
       (SELECT count(*) FROM pg_inherits i WHERE i.inhparent = c.oid) AS partitions,
       CASE WHEN c.relkind IN ('v', 'm') THEN pg_get_viewdef(c.oid, true) END AS definition
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = ANY(%s) AND c.relkind IN ('r', 'p', 'v', 'm', 'f') AND NOT c.relispartition
  AND NOT EXISTS (SELECT 1 FROM pg_depend d
                  WHERE d.classid = 'pg_class'::regclass AND d.objid = c.oid AND d.deptype = 'e')
ORDER BY n.nspname, c.relname"""

COLUMNS = """
SELECT a.attrelid AS oid, a.attname AS name, format_type(a.atttypid, a.atttypmod) AS type_name,
       a.attnotnull AS not_null, pg_get_expr(d.adbin, d.adrelid) AS default_value,
       a.attidentity AS identity_kind, to_jsonb(a) ->> 'attgenerated' AS generated,
       col_description(a.attrelid, a.attnum) AS comment
FROM pg_attribute a LEFT JOIN pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
WHERE a.attrelid = ANY(%s) AND a.attnum > 0 AND NOT a.attisdropped
ORDER BY a.attrelid, a.attnum"""

CONSTRAINTS = """
SELECT conrelid AS oid, conname AS name, pg_get_constraintdef(oid, true) AS definition
FROM pg_constraint
WHERE conrelid = ANY(%s) AND contype IN ('p', 'u', 'f', 'c', 'x')
ORDER BY conrelid, array_position(ARRAY['p', 'u', 'f', 'c', 'x'], contype::text), conname"""

INDEXES = """
SELECT i.indrelid AS oid, pg_get_indexdef(i.indexrelid) AS definition
FROM pg_index i
WHERE i.indrelid = ANY(%s) AND NOT EXISTS (
    SELECT 1 FROM pg_constraint c
    WHERE c.conindid = i.indexrelid AND c.conrelid = i.indrelid AND c.contype IN ('p', 'u', 'x'))
ORDER BY i.indrelid, 2"""

POLICIES = """
SELECT polrelid AS oid, polname AS name, pg_get_expr(polqual, polrelid) AS using_rule,
       pg_get_expr(polwithcheck, polrelid) AS check_rule,
       CASE polcmd WHEN 'r' THEN 'SELECT' WHEN 'a' THEN 'INSERT' WHEN 'w' THEN 'UPDATE'
                   WHEN 'd' THEN 'DELETE' ELSE 'ALL' END AS command
FROM pg_policy WHERE polrelid = ANY(%s) ORDER BY polrelid, polname"""

TRIGGERS = """
SELECT tgrelid AS oid, pg_get_triggerdef(oid, true) AS definition
FROM pg_trigger WHERE tgrelid = ANY(%s) AND NOT tgisinternal ORDER BY tgrelid, tgname"""

ENUMS = """
SELECT n.nspname AS schema, t.typname AS name,
       array_agg(e.enumlabel::text ORDER BY e.enumsortorder) AS labels
FROM pg_type t JOIN pg_enum e ON e.enumtypid = t.oid JOIN pg_namespace n ON n.oid = t.typnamespace
WHERE n.nspname = ANY(%s)
GROUP BY n.nspname, t.typname ORDER BY n.nspname, t.typname"""

FUNCTIONS = """
SELECT n.nspname AS schema, p.proname AS name, pg_get_function_arguments(p.oid) AS arguments,
       pg_get_function_result(p.oid) AS result, obj_description(p.oid, 'pg_proc') AS comment
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = ANY(%s)
  AND NOT EXISTS (SELECT 1 FROM pg_depend d
                  WHERE d.classid = 'pg_proc'::regclass AND d.objid = p.oid AND d.deptype = 'e')
ORDER BY n.nspname, p.proname, 3"""


def connect(host, port, database, user, password):
    import psycopg

    local = host in ("localhost", "127.0.0.1", "::1")
    connection = psycopg.connect(
        host=host, port=port, dbname=database, user=user, password=password, connect_timeout=15,
        sslmode=os.environ.get("PGSSLMODE") or ("prefer" if local else "require"),
        application_name="knowledge-export")
    connection.read_only = True
    return connection


def read(connection):
    cursor = connection.cursor()
    schemas = [row["name"] for row in fetch(cursor, SCHEMAS)]
    relations = fetch(cursor, RELATIONS, [schemas])
    ids = [relation["oid"] for relation in relations]
    columns, constraints, indexes, policies, triggers = (
        group(fetch(cursor, sql, [ids]), "oid") for sql in (COLUMNS, CONSTRAINTS, INDEXES, POLICIES, TRIGGERS))

    tables = []
    for relation in relations:
        key = (relation["oid"],)
        item = table(relation["schema"], relation["name"], KINDS[relation["kind"]],
                     relation["comment"], relation["definition"])
        if relation["partition_key"]:
            item["partition"] = f"{relation['partition_key']}, {relation['partitions']} partition(s)"
        for row in columns.get(key, []):
            default = row["default_value"]
            if row["identity_kind"]:
                default = "identity"
            elif row["generated"]:
                default = f"computed: {default}"
            item["columns"].append(column(row["name"], row["type_name"], not row["not_null"], default, row["comment"]))
        item["keys"] = [f"`{row['name']}`: {row['definition']}" for row in constraints.get(key, [])]
        item["indexes"] = [f"{row['definition']};" for row in indexes.get(key, [])]
        if relation["row_security"]:
            item["policies"].append("Row-level security is enabled.")
        for row in policies.get(key, []):
            rules = [f"{label} {row[name]}" for label, name in
                     (("USING", "using_rule"), ("WITH CHECK", "check_rule")) if row[name]]
            item["policies"].append(f"`{row['name']}` ({row['command']}): {'; '.join(rules)}")
        item["triggers"] = [f"{row['definition']};" for row in triggers.get(key, [])]
        tables.append(item)

    types = fetch(cursor, ENUMS, [schemas])
    routines = [routine(row["schema"], row["name"], row["arguments"], row["result"], row["comment"])
                for row in fetch(cursor, FUNCTIONS, [schemas])]
    return {"tables": tables, "types": types, "routines": routines}
