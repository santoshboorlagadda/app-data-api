"""One module per database type.

To support another database, add a module here with LABEL, PACKAGE, DRIVER, PORT, DATABASE_LABEL,
USER_OPTIONAL, connect(host, port, database, user, password) and read(connection).
read() returns {"tables": [...], "types": [...], "routines": [...]} built with the helpers below.
Also add its name to TYPES in database_export.py.
"""


def fetch(cursor, sql, params=None):
    """Run a query and return each row as a dict with lower-case keys."""
    if params is None:
        cursor.execute(sql)
    else:
        cursor.execute(sql, params)
    names = [item[0].lower() for item in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def group(rows, *keys):
    grouped = {}
    for row in rows:
        grouped.setdefault(tuple(row[key] for key in keys), []).append(row)
    return grouped


def table(schema, name, kind, comment=None, definition=None):
    return {"schema": schema, "name": name, "kind": kind, "comment": comment, "definition": definition,
            "partition": None, "columns": [], "keys": [], "indexes": [], "policies": [], "triggers": []}


def column(name, type_name, nullable, default=None, comment=None):
    return {"name": name, "type": type_name, "nullable": nullable, "default": default, "comment": comment}


def routine(schema, name, arguments, returns=None, comment=None):
    return {"schema": schema, "name": name, "arguments": arguments, "returns": returns, "comment": comment}
