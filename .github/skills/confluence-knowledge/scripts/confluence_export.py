#!/usr/bin/env python3
"""Export Confluence pages to Markdown. Python 3.9+, standard library only.

Settings (environment variables, set once for all projects):
  CONFLUENCE_URL    Cloud: your https://...atlassian.net/wiki address
                    Data Center: the address you open Confluence with
  CONFLUENCE_EMAIL  Cloud only
  CONFLUENCE_TOKEN  Cloud: id.atlassian.com > Security > API tokens
                    (scoped token: search:confluence, read:confluence-content.all)
                    Data Center: your profile > Personal Access Tokens

Commands:
  confluence_export.py search "application name" [--space KEY]
  confluence_export.py export PAGE_ID_OR_URL [...] --name "application name"
"""
import argparse
import base64
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

GATEWAY = "https://api.atlassian.com/ex/confluence"
MAX_ATTACHMENT = 10 * 1024 * 1024
TEXT_FILES = {
    ".cfg", ".conf", ".config", ".cs", ".csv", ".env", ".http", ".ini", ".java", ".js", ".json", ".md",
    ".properties", ".ps1", ".py", ".sh", ".sql", ".toml", ".ts", ".txt", ".xml", ".yaml", ".yml",
}

# Values that are clearly secrets are replaced. Anything that only looks close is reported.
CLEAR_SECRET = re.compile(
    r"""((?:password|passwd|pwd|secret(?:[-_]?(?:access[-_]?)?key)?|token|api[-_]?key|access[-_]?key)"""
    r"""["']?(?:\*\*)?\s*[=:]\s*(?:\*\*)?\s*["']?)"""
    r"""(?=[^\s"';,|<>\[\]]*[0-9!@#$%^&*+=/])[^\s"';,|<>\[\]]{6,}"""
    r"""|AKIA[0-9A-Z]{16}"""
    r"""|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{5,}"""
    r"""|-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)""",
    re.IGNORECASE | re.DOTALL,
)
URL_PASSWORD = re.compile(r"(://[^/\s:@]+:)[^/\s@\[]+(?=@)")
POSSIBLE_SECRET = re.compile(
    r"""(password|passwd|pwd|secret|token|api[-_ ]?key|access[-_ ]?key)["']?\s*([:=]|\|)"""
    r"""|Bearer\s+[\w.-]{20,}|\[REDACTED\]""",
    re.IGNORECASE,
)


class Failure(Exception):
    """A problem to show the developer without a stack trace."""


# ---------------------------------------------------------------- Confluence


def setting(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise Failure(f"Set the {name} environment variable, then restart VS Code or the terminal.")
    return value


class Confluence:
    def __init__(self):
        url = re.split(r"/(?:spaces|pages|display)(?:/|$)", setting("CONFLUENCE_URL").rstrip("/"))[0]
        parts = urllib.parse.urlsplit(url)
        host = parts.hostname or ""
        if parts.scheme != "https" and host not in ("localhost", "127.0.0.1"):
            raise Failure("CONFLUENCE_URL must start with https://")

        self.cloud = host.endswith(".atlassian.net")
        self.origin = f"{parts.scheme}://{parts.netloc}"
        self.site = f"{self.origin}/wiki" if self.cloud else url
        self.api = self.site

        token = setting("CONFLUENCE_TOKEN")
        if self.cloud:
            pair = f"{setting('CONFLUENCE_EMAIL')}:{token}".encode()
            self.authorization = "Basic " + base64.b64encode(pair).decode()
        else:
            self.authorization = "Bearer " + token

    def open(self, url):
        request = urllib.request.Request(url, headers={"Accept": "*/*"})
        # "Unredirected" means the token is never passed on if the server redirects elsewhere.
        request.add_unredirected_header("Authorization", self.authorization)
        for attempt in range(4):
            try:
                return urllib.request.urlopen(request, timeout=60)
            except urllib.error.HTTPError as error:
                if error.code != 429 or attempt == 3:
                    raise
                wait = error.headers.get("Retry-After", "")
                time.sleep(min(int(wait), 60) if wait.isdigit() else 5)

    def read_json(self, url):
        with self.open(url) as response:
            body = response.read()
        try:
            return json.loads(body)
        except ValueError:
            raise Failure("Confluence returned a web page, not data. Check CONFLUENCE_URL and the token.") from None

    def get(self, path):
        try:
            return self.read_json(self.api + path)
        except urllib.error.HTTPError as error:
            if not (self.cloud and self.api == self.site and error.code in (401, 403)):
                raise
        # Scoped Atlassian tokens only work through api.atlassian.com
        cloud_id = self.read_json(f"{self.origin}/_edge/tenant_info")["cloudId"]
        self.api = f"{GATEWAY}/{cloud_id}/wiki"
        return self.read_json(self.api + path)

    def search(self, cql, expand):
        query = urllib.parse.urlencode({"cql": cql, "expand": expand, "limit": 25})
        path = f"/rest/api/content/search?{query}"
        while path:
            data = self.get(path)
            yield from data.get("results", [])
            link = data.get("_links", {}).get("next")
            path = link[link.index("/rest/api/"):] if link else None

    def body(self, page):
        html = page.get("body", {}).get("export_view", {}).get("value")
        if html is None and self.cloud:
            data = self.get(f"/api/v2/pages/{page['id']}?body-format=export_view")
            html = data.get("body", {}).get("export_view", {}).get("value")
        if html is None:
            raise Failure(f"Confluence did not return the content of '{page['title']}'.")
        return html

    def attachments(self, page_ids):
        found, warnings = {}, []
        try:
            for start in range(0, len(page_ids), 25):
                cql = f"type = attachment and container in ({','.join(page_ids[start:start + 25])})"
                for item in self.search(cql, "container,extensions"):
                    found.setdefault(item["container"]["id"], []).append(item)
        except (urllib.error.URLError, Failure) as error:
            warnings.append(f"Attachments were not listed: {error}")
        return found, warnings

    def download(self, item):
        """Return (data, None), or (None, reason) if the file was not downloaded."""
        too_big = "not downloaded, larger than 10 MB"
        if item.get("extensions", {}).get("fileSize", 0) > MAX_ATTACHMENT:
            return None, too_big
        if self.cloud:
            page_id_ = item["container"]["id"]
            url = f"{self.api}/rest/api/content/{page_id_}/child/attachment/{item['id']}/download"
        else:
            url = self.site + item["_links"]["download"]
        try:
            with self.open(urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]")) as response:
                data = response.read(MAX_ATTACHMENT + 1)
        except (urllib.error.URLError, OSError) as error:
            return None, f"download failed, {error}"
        return (None, too_big) if len(data) > MAX_ATTACHMENT else (data, None)


# ---------------------------------------------------------------- HTML to Markdown


class Node:
    def __init__(self, tag, attrs=()):
        self.tag = tag
        self.attrs = {key: value or "" for key, value in attrs}
        self.children = []


class TreeBuilder(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, attrs))

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def raw_text(node):
    if isinstance(node, str):
        return node
    return "\n" if node.tag == "br" else "".join(raw_text(child) for child in node.children)


def wrap(text, mark):
    core = text.strip()
    if not core:
        return text
    return (" " if text[0] == " " else "") + mark + core + mark + (" " if text[-1] == " " else "")


def tidy(markdown):
    """Remove stray spaces and extra blank lines, leaving code blocks as they are."""
    lines, fence, blank = [], "", True
    for line in markdown.split("\n"):
        line = line.rstrip()
        if not fence:
            if len(line) > 1 and line[0] == " " and line[1] != " ":
                line = line[1:]
            if not line and blank:
                continue
            opening = re.match(r"(?:[\s>]|- |\d+\. )*(`{3,})", line)
            fence = opening.group(1) if opening else ""
        elif re.match(rf"[\s>]*{fence}$", line):
            fence = ""
        lines.append(line)
        blank = not line
    return "\n".join(lines).strip("\n")


def table_rows(node):
    for child in node.children:
        if isinstance(child, str):
            continue
        if child.tag == "tr":
            yield child
        elif child.tag != "table":
            yield from table_rows(child)


def span(cell, name):
    value = cell.attrs.get(name, "")
    return int(value) if value.isdigit() and int(value) > 0 else 1


def fill_merged(cells, covered):
    """Repeat the text of cells that are merged downwards from a row above."""
    while len(cells) in covered:
        column = len(cells)
        cells.append(covered[column][1])
        covered[column][0] -= 1
        if not covered[column][0]:
            del covered[column]


class MarkdownWriter:
    def __init__(self, base_url, files):
        self.base_url = base_url
        self.files = files  # attachment title -> local link
        self.table_depth = 0
        self.table_code = []

    def inner(self, node):
        return "".join(self.render(child) for child in node.children)

    def render(self, node):
        if isinstance(node, str):
            return re.sub(r"\s+", " ", node)
        tag = node.tag
        if tag in ("script", "style"):
            return ""
        if tag == "br":
            return "\n"
        if tag == "hr":
            return "\n\n---\n\n"
        if tag == "pre":
            return self.code(node)
        if tag == "table":
            return self.table(node)
        if tag in ("ul", "ol"):
            return "\n" + self.bullets(node) + "\n"
        if tag == "img":
            return self.image(node)
        if tag == "a":
            return self.link(node)

        text = self.inner(node)
        if re.fullmatch("h[1-6]", tag):
            return f"\n\n{'#' * int(tag[1])} {text.strip()}\n\n"
        if tag in ("p", "div"):
            return f"\n\n{text.strip()}\n\n"
        if tag == "blockquote":
            return "\n\n> " + tidy(text).replace("\n", "\n> ") + "\n\n"
        marks = {"strong": "**", "b": "**", "em": "*", "i": "*", "code": "`"}
        return wrap(text, marks[tag]) if tag in marks else text

    def local_file(self, url):
        return self.files.get(urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1]))

    def link(self, node):
        label = self.inner(node).strip()
        href = node.attrs.get("href", "")
        if not label or not href or href.startswith("#"):
            return label
        local = self.local_file(href) if "/attachments/" in href else None
        url = local or urllib.parse.urljoin(self.base_url, href).replace("(", "%28").replace(")", "%29")
        return f"[{label}]({url})"

    def image(self, node):
        if "emoticon" in node.attrs.get("class", ""):
            return node.attrs.get("alt", "")
        source = node.attrs.get("src", "")
        source = "" if source.startswith("data:") else source
        attachment = node.attrs.get("data-linked-resource-default-alias", "")
        file_name = urllib.parse.unquote(urllib.parse.urlsplit(source).path.rsplit("/", 1)[-1])
        label = node.attrs.get("alt") or attachment or file_name or "embedded image"
        local = self.files.get(attachment) or self.local_file(source)
        return f"![{label}]({local})" if local else f"[image: {label}]"

    def code(self, node):
        code = raw_text(node).strip("\r\n")
        brush = re.search(r"brush:\s*([\w#+-]+)", node.attrs.get("data-syntaxhighlighter-params", ""))
        fence = "````" if "```" in code else "```"
        block = f"{fence}{brush.group(1) if brush else ''}\n{code}\n{fence}"
        if not self.table_depth:
            return f"\n\n{block}\n\n"
        # A Markdown table cell can't hold a code block, so it goes below the table.
        self.table_code.append(block)
        return f"(code {len(self.table_code)} below)"

    def bullets(self, node):
        lines, number = [], 1
        for child in node.children:
            if isinstance(child, str):
                continue
            if child.tag == "li":
                marker = f"{number}. " if node.tag == "ol" else "- "
                number += 1
                lines.append(marker + tidy(self.inner(child)).replace("\n", "\n" + " " * len(marker)))
            elif child.tag in ("ul", "ol"):
                lines.append("  " + self.bullets(child).replace("\n", "\n  "))
        return "\n".join(lines).rstrip()

    def table(self, node):
        self.table_depth += 1
        grid, covered = [], {}  # covered: column -> [rows left, text]
        for row in table_rows(node):
            cells = []
            for cell in row.children:
                if isinstance(cell, str) or cell.tag not in ("td", "th"):
                    continue
                fill_merged(cells, covered)
                text = tidy(self.inner(cell)).replace("|", "\\|").replace("\n\n", "\n").replace("\n", "<br>")
                height = span(cell, "rowspan")
                for offset in range(span(cell, "colspan")):
                    value = text if offset == 0 else ""
                    if height > 1:
                        covered[len(cells)] = [height - 1, value]
                    cells.append(value)
            fill_merged(cells, covered)
            if cells:
                grid.append(cells)
        self.table_depth -= 1

        width = max((len(row) for row in grid), default=0)
        lines = []
        for index, cells in enumerate(grid):
            lines.append("| " + " | ".join(cells + [""] * (width - len(cells))) + " |")
            if index == 0:
                lines.append("|---" * width + "|")
        text = "\n".join(lines)
        if not self.table_depth:
            for number, block in enumerate(self.table_code, 1):
                text += f"\n\nCode {number}:\n\n{block}"
            self.table_code = []
        return f"\n\n{text}\n\n"


def to_markdown(html, base_url, files):
    builder = TreeBuilder()
    builder.feed(html.replace("\r\n", "\n"))
    builder.close()
    return tidy(MarkdownWriter(base_url, files).render(builder.root))


# ---------------------------------------------------------------- Files


def slug(title):
    """A file name that is safe on Windows, macOS and Linux."""
    name = re.sub(r"[^\w]+", "-", title).strip("-")[:40].rstrip("-")
    if re.fullmatch(r"(?i)con|prn|aux|nul|com\d|lpt\d", name):
        name = f"page-{name}"
    return name or "page"


def safe_name(file_name):
    stem, extension = os.path.splitext(file_name.replace("\\", "/").rsplit("/", 1)[-1])
    return slug(stem) + re.sub(r"[^\w.]", "", extension)[:12]


def quoted(value):
    return json.dumps(value or "", ensure_ascii=False)


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.encode("utf-8", "surrogateescape") if isinstance(content, str) else content)


def scan(text):
    """Replace clear secrets. Return the text and a note if a developer should look."""
    text, first = CLEAR_SECRET.subn(lambda match: (match.group(1) or "") + "[REDACTED]", text)
    text, second = URL_PASSWORD.subn(r"\1[REDACTED]", text)
    if first + second:
        return text, f"{first + second} value(s) replaced with [REDACTED], check for others"
    if POSSIBLE_SECRET.search(text.replace("**", "").replace("\\", "")):
        return text, "please check"
    return text, ""


def remove_previous(folder, files):
    """Delete only what the last export wrote, then any folders left empty."""
    root = folder.resolve()
    for relative in files:
        target = (folder / relative).resolve()
        if root in target.parents and target.is_file():
            target.unlink()
    for directory in sorted(folder.rglob("*"), reverse=True):
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()


# ---------------------------------------------------------------- Commands


def page_id(reference):
    match = re.search(r"(?:^|/pages/|[?&]pageId=)(\d+)(?=$|[/?&#])", reference.strip())
    if not match:
        raise Failure(f"'{reference}' is not a page ID, or a page URL that contains one.")
    return match.group(1)


def search(api, name, space):
    escaped = name.replace("\\", "\\\\").replace('"', '\\"')
    cql = f'type = page and title ~ "{escaped}"'
    if space:
        cql += f' and space = "{space}"'

    pages = []
    for page in api.search(cql, "space,ancestors"):
        pages.append(page)
        if len(pages) == 50:
            break
    if not pages:
        raise Failure("No pages found. Try fewer words from the name.")

    # Exact titles first, then pages nearest the top of a space.
    pages.sort(key=lambda p: (p["title"].lower() != name.lower(), len(p.get("ancestors", []))))
    for page in pages:
        above = " > ".join(a.get("title", "") for a in page.get("ancestors", []))
        key = page.get("space", {}).get("key", "?")
        print(f"{page['id']}  [{key}]  {page['title']}   (under: {above or 'top level'})")


def export(api, references, name, out):
    folder = Path(out) / slug(name)
    manifest_file = folder / "manifest.json"
    if folder.is_dir() and any(folder.iterdir()) and not manifest_file.is_file():
        raise Failure(f"{folder.as_posix()} has files this script did not create. Use another --name or --out.")
    previous = json.loads(manifest_file.read_text(encoding="utf-8")) if manifest_file.is_file() else {}

    # Fetch all pages before touching any file, so a failure keeps the last export.
    pages = {}
    for reference in references:
        top = page_id(reference)
        cql = f"(id = {top} or ancestor = {top}) and type = page"
        found = list(api.search(cql, "body.export_view,ancestors,version"))
        if not found:
            raise Failure(f"No page found for ID {top}. Check the ID and your access.")
        for page in found:
            pages.setdefault(page["id"], (page, top))

    paths, bodies, used = {}, {}, {"index"}
    for pid in sorted(pages, key=int):
        page, top = pages[pid]
        ancestors = page.get("ancestors", [])
        ids = [a["id"] for a in ancestors]
        chain = ancestors[ids.index(top):] if top in ids else []
        path = "/".join(slug(item.get("title", "page")) for item in chain + [page])
        if path.lower() in used:
            path += f"-{pid}"
        used.add(path.lower())
        paths[pid] = path
        bodies[pid] = api.body(page)

    attachments, warnings = api.attachments(list(paths))
    files = {}
    for pid, items in attachments.items():
        taken = set()
        for item in items:
            file_name = safe_name(item["title"])
            if file_name.lower() in taken:
                file_name = f"{item['id']}-{file_name}"
            taken.add(file_name.lower())
            files.setdefault(pid, []).append((item, file_name))

    planned = ["index.md", ".gitignore"] + [f"{path}.md" for path in paths.values()]
    planned += [f"{paths[pid]}.files/{file_name}" for pid, items in files.items() for _, file_name in items]
    folder.mkdir(parents=True, exist_ok=True)
    remove_previous(folder, previous.get("files", []))
    write(manifest_file, json.dumps({"files": planned}, indent=2))
    write(folder / ".gitignore", "*\n")  # raw wiki content stays out of git

    flagged, downloaded = [], 0
    for pid, path in paths.items():
        page = pages[pid][0]
        links, listing = {}, []
        for item, file_name in files.get(pid, []):
            title = item["title"]
            data, problem = api.download(item)
            if problem:
                listing.append(f"- {title} ({problem.split(',')[0]})")
                warnings.append(f"{title}: {problem}")
                continue
            target = folder / f"{path}.files" / file_name
            if target.suffix.lower() in TEXT_FILES:
                text, note = scan(data.decode("utf-8", "surrogateescape"))
                data = text.encode("utf-8", "surrogateescape")
                if note:
                    flagged.append(f"{target.as_posix()}: {note}")
            write(target, data)
            downloaded += 1
            links[title] = f"{path.rsplit('/', 1)[-1]}.files/{file_name}"
            listing.append(f"- [{title}]({links[title]})")

        markdown = to_markdown(bodies[pid], api.site + "/", links)
        if listing:
            markdown += "\n\n## Attachments\n\n" + "\n".join(listing)
        markdown, note = scan(markdown)
        if note:
            flagged.append(f"{(folder / path).as_posix()}.md: {note}")

        header = "\n".join([
            "---",
            "type: Confluence Page",
            f"title: {quoted(page['title'])}",
            f"resource: {quoted(api.site + page.get('_links', {}).get('webui', ''))}",
            f"timestamp: {quoted(page.get('version', {}).get('when'))}",
            "---",
        ])
        write(folder / f"{path}.md", f"{header}\n\n{markdown}\n")

    index = [f"# {name}: Confluence pages", ""]
    for pid in sorted(paths, key=lambda p: paths[p].replace("/", "\x01")):
        label = pages[pid][0]["title"].replace("[", "(").replace("]", ")")
        index.append(f"{'  ' * paths[pid].count('/')}- [{label}]({paths[pid]}.md)")
    write(folder / "index.md", "\n".join(index) + "\n")

    now = {pid: {"version": pages[pid][0].get("version", {}).get("number"), "file": f"{paths[pid]}.md"}
           for pid in paths}
    before = previous.get("pages", {})
    changes = {
        "new": [now[p]["file"] for p in now if p not in before],
        "changed": [now[p]["file"] for p in now if p in before and now[p] != before[p]],
        "removed": [before[p]["file"] for p in before if p not in now],
    }
    manifest = {"files": planned, "pages": now, "changes": changes if before else {}}
    write(manifest_file, json.dumps(manifest, indent=2))

    print(f"Exported {len(paths)} pages and {downloaded} attachments to {folder.as_posix()}")
    print(f"Start with {(folder / 'index.md').as_posix()}")
    if before:
        lines = [f"  {kind}: {file}" for kind, names in changes.items() for file in names]
        print("\n".join(["Changes since the last export:"] + lines) if lines else "No page changes since last export.")
    for heading, items in (("Passwords or tokens:", flagged), ("Warnings:", warnings)):
        if items:
            print("\n".join([heading] + [f"  {item}" for item in items]))


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Export Confluence pages to Markdown.")
    commands = parser.add_subparsers(dest="command", required=True)
    find = commands.add_parser("search", help="find pages by title")
    find.add_argument("name")
    find.add_argument("--space", help="limit to one space key")
    save = commands.add_parser("export", help="export pages and everything under them")
    save.add_argument("pages", nargs="+", help="page IDs or page URLs")
    save.add_argument("--name", required=True, help="application name, used as the folder name")
    save.add_argument("--out", default="docs/confluence-export")
    args = parser.parse_args()

    try:
        api = Confluence()
        if args.command == "search":
            search(api, args.name, args.space)
        else:
            export(api, args.pages, args.name, args.out)
    except Failure as error:
        sys.exit(str(error))
    except urllib.error.HTTPError as error:
        sys.exit(f"Confluence returned {error.code} {error.reason}. Check the URL, email, token and your access.")
    except urllib.error.URLError as error:
        hint = ""
        if isinstance(error.reason, ssl.SSLCertVerificationError):
            hint = "\nSet SSL_CERT_FILE to your company's CA certificate file. Do not turn verification off."
        sys.exit(f"Could not connect to Confluence: {error.reason}{hint}")


if __name__ == "__main__":
    main()
