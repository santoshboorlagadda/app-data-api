# Knowledge skills for GitHub Copilot

| Skill | What it does |
|---|---|
| confluence-knowledge | Exports an application's Confluence pages, then drafts knowledge files and rules for review |
| database-knowledge | Exports PostgreSQL, Oracle or SQL Server structure (no rows) to Markdown |
| implement-story | Implements a user story using that knowledge |

## Setup

1. Copy the three folders to `~/.copilot/skills/` (Windows: `%USERPROFILE%\.copilot\skills\`) to use them in every project.
2. Set these environment variables: `CONFLUENCE_URL`, `CONFLUENCE_TOKEN`, and `CONFLUENCE_EMAIL` (atlassian.net only). Never put a token in a file.
3. Install Python 3.10 or later, and the driver for your database: `pip install "psycopg[binary]"`, `pip install oracledb` or `pip install mssql-python`.

## Use, from your project folder

1. In Copilot Chat: `/confluence-knowledge Orders API` (use your application's name).
2. In your terminal: `python <skills folder>/database-knowledge/scripts/database_export.py --type postgres`
3. Review `docs/knowledge/REVIEW.md` and the files it lists.
4. In Copilot Chat: `/implement-story` with the story number and details.

Do not commit exported company content to a public repository.

## Tested so far

- PostgreSQL export: against a real PostgreSQL 16 server.
- Confluence export: against a mock only.
- Oracle and SQL Server export: with stand-in drivers only, not a real server.
