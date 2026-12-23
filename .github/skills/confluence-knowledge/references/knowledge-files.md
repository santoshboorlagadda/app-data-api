# Knowledge files

Create them in `docs/knowledge/`. Create a file only when there is real content for it. Split a long file into a folder, such as one file per table.

| File | What it holds |
|---|---|
| overview.md | Purpose, users, main features |
| architecture.md | Components, request flow, authentication, authorization, headers, dependencies |
| interfaces.md | Endpoints, events and jobs: route, method, inputs, outputs, errors, samples |
| data.md | How queries are built, linking to the table files in database/ |
| domain.md | Business terms |
| operations.md | Build, run, deploy, configuration, logs, troubleshooting |

## How to write them
1. Read `index.md` first, then only the pages and attachments each file needs.
2. Start each file with YAML front matter: `type`, `title`, `description`, `sources` (page links).
3. Check technical facts against the code and database schema in this repository.
4. Confirmed facts go in the main text. Put anything else under "Not verified", with the page link.
5. Business terms can come from the wiki alone.
6. Where the wiki and code differ, write what the code does and list the difference under "Conflicts".
7. If you cannot view a linked image or diagram, list it in REVIEW.md for the developer to describe.
