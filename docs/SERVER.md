# Running a Dine MCP server

A hardened [Compose example](../compose.yml) provides a read-only root, dropped capabilities and a
private state volume. Set `DINE_IMAGE` to a verified immutable image digest for deployment.
Configure the HTTP Host/Origin allowlists for your proxy before accepting remote clients.

Set `MCP_BEARER_TOKEN` to a private random value of at least 32 characters. Use the same
token in your HTTP client. From a source checkout, run `uv sync --locked` and then
`uv run dine-mcp --transport http`. To use the container instead, export the token and
`DINE_IMAGE` in your shell, then run the following command.

```sh
docker run -d -p 127.0.0.1:8000:8000 -v dine-state:/state \
  -e MCP_BEARER_TOKEN \
  "${DINE_IMAGE:?set a verified immutable image digest}"
```

The MCP endpoint is `/mcp` (streamable HTTP, stateless JSON); `/health` is open. Who is calling
decides which share of the request budget is used:

| Mode | Set | Person |
|---|---|---|
| single | `MCP_BEARER_TOKEN` | one person, `owner` |
| users (standalone multi-user) | `DINE_USERS_FILE`; `dine-mcp users add <id> --file users.toml` prints that user's token once | the user whose token was presented |
| gateway | `MCP_BEARER_TOKEN` (the gateway's) and `DINE_PERSON_HEADER` (e.g. `X-Person`) | the validated person the authenticating gateway asserts; a record is created on first contact |
| stdio | `--transport stdio` | the local user |

| Variable | Default | Meaning |
|---|---|---|
| `DINE_STATE_DIR` | `$XDG_STATE_HOME/dine-mcp` (`/state` in the image) | venues, budgets, breakers, the roster |
| `DINE_OVERRIDES` | none | operator switches (below) |
| `DINE_PLACES` | `google` | `none` turns off venue search by name (links still work) |
| `DINE_GOOGLE_DAILY_BUDGET` | `200` | Google Maps requests per day |
| `DINE_WEBSITE_DISCOVERY` | `0` | `1` enables bounded HTML discovery on the venue website supplied by the place source |
| `DINE_DEADLINE_SECONDS` | `30` | end-to-end timeout for find/get/check and explicit canaries |
| `DINE_HTTP_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` | explicit HTTP Host allowlist; add your reverse proxy hostname |
| `DINE_HTTP_ALLOWED_ORIGINS` | empty | comma-separated exact cross-origin HTTP origins; same-origin is accepted |
| `DINE_APPS` | `0` | Set to `1` for the optional MCP Apps availability grid; text results remain available |
| `DINE_HOST`, `DINE_PORT` | `127.0.0.1`, `8000` | HTTP listen address |

**Overrides** (`DINE_OVERRIDES`, TOML) are the operator's only switch, applied at start-up:

```toml
disabled = false                 # true: find/get/check refuse before external work
[providers.tablecheck]
access_mode = "listing"          # stop reading availability; return links only (never raise a mode)
[providers.sevenrooms]
enabled = false                  # off entirely
```

Each provider is paced to one request every two seconds, one at a time, within a daily budget
shared by everyone on the server (each person may use half of it), and pauses for at least five
minutes when it pushes back (429, 401 or 403, or a bot check). It never retries or solves a challenge.

When website discovery is enabled, find/get/check may read the current place-source website if
no booking channel is known. It recognizes supported anchors and iframe/button attributes without
JavaScript or crawling. Multiple distinct venue widgets are ambiguous and produce no inferred
channel. Detected links are provisional (`source=website`, `verified=false`), cached for at most a
day and never beyond the place-source record; they do not create permanent venue aliases.

Booking-provider hosts stay behind their adapters; website discovery cannot bypass their pinned
operations or budgets. A source website already naming a supported booking venue is recognized
without fetching it. Website reads use a separate credential-free client, a 512 kB decoded-body cap and a five-second
optional-enrichment deadline. HTTPS, public DNS and exact-host redirects are enforced. All sites
share 50 reads per day, half per person, paced one second apart; redirects count too. Failed reads
back off for 15 minutes, and refusals share a persistent pause. Directory results survive discovery
failure. `dine_status` reports the feature's aggregate budget and pause without reading websites.
Disable it and restart to remove cached discovery data. Website requests omit tracking parameters and fragments; source URLs with other queries and
redirects carrying queries are refused. Discovery stores only query-free recognized booking links,
with no raw HTML or cookies. Original place data follows its usual retention policy.

Authentication, operator actions, revocation and shared data are documented in
[docs/PERMISSIONS.md](PERMISSIONS.md).

## Optional availability grid

Set `DINE_APPS=1` to advertise `ui://dine/availability.html` to MCP Apps hosts.
The bundled view shows venues against venue-local service dates, including after-midnight slots,
observation timestamps and unknown coverage. Filters run locally. Each venue has a booking button when a link is available. Individual times are labels. The button asks the
host to open an HTTPS link only after a click; the view never calls providers or tools itself.
Clients without Apps continue to receive the text and structured result. The option defaults off.

The view's footer and retained JSON logs identify the installed application version and full
source revision; logs also carry an opaque process instance. Image builds require `VERSION`
matching `pyproject.toml` and a full hexadecimal `VCS_REF` before packaging. Image tags and
digests remain delivery evidence. Source development reports an explicit `unknown` revision;
runtime environment variables cannot relabel an installed build.

Development needs Node 22+ for `make ui` (rebuild) and `make ui-check` (locked dependencies,
reproducible bundle/notices and offline rendering/SDK tests). Python installations need no Node.
See [roadmap](ROADMAP.md) for the remaining provider and connection prerequisites.

The generated [interface reference](reference.md) records complete MCP discovery
(including the optional App profile) and CLI parser declarations. Run
`python scripts/surface.py update` after a deliberate interface change and review
`surface.json` with the reference diff. `make check` refuses missing or stale
baselines. Environment and configuration coverage is explicitly partial while
those declarations remain distributed across the loaders; this reference does
not replace the configuration guidance above. Image smoke compares the installed
entry point's complete discovery schemas and synthetic success/error behavior.
