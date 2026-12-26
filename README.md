# Dine MCP

<!-- mcp-name: io.github.benjamin-di/dine-mcp -->

**Which restaurant has a table closest to 7:30?** Give your assistant a shortlist
of restaurant names or booking links. Dine compares availability across
**SevenRooms, TableCheck and ResDiary** and gives you a link to book directly.

Dine runs locally with an [MCP](https://modelcontextprotocol.io) client or from the command line.
Checking availability requires no provider API keys or restaurant accounts.
**You make the reservation.** Dine never books, holds or cancels a table.

> **You** · Can Harbour Grill, Garden Room or Cedar Kitchen in Singapore seat four
> next Friday between 7 and 9 pm? We’d prefer 7:30. Show bookable times only.
>
> **Assistant** · Two options are within 15 minutes of 7:30. Harbour Grill has a
> table at **7:15 pm** and Garden Room has one at **7:45 pm**.

| Restaurant | Booking site | Friday evening, local time |
|---|---|---|
| Harbour Grill | SevenRooms | **7:15 pm**, 8:30 pm |
| Garden Room | ResDiary | 7:00 pm, **7:45 pm**, 8:15 pm |
| Cedar Kitchen | TableCheck | No times shown. The date may still be unreleased. |

> **You** · Let’s go with Garden Room. Send me the link.
>
> **Assistant** · **Open Garden Room on ResDiary** · Friday, 7:45 pm, four guests.
> Select the table and finish booking on ResDiary.

*Fictional example. The real link opens with the date, time and party size filled in
where supported. Availability can change before you book.*

Check the [supported sites and countries](#supported-booking-sites) for your shortlist.
Other restaurants may only return a website or contact details.

## Quick start

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) for the `uvx` command.
Dine requires Python 3.12 or newer. Run this in a terminal.

```sh
uvx dine-mcp --version
```

The first run downloads Dine and prints `dine-mcp` followed by its version.
It makes no requests to restaurants or booking sites.

### Connect your assistant

Choose your client below. It starts Dine for you.

<details>
<summary><strong>Claude Code</strong></summary>

```sh
claude mcp add dine -- uvx dine-mcp --transport stdio
```

</details>

<details>
<summary><strong>Codex</strong></summary>

```sh
codex mcp add dine -- uvx dine-mcp --transport stdio
```

</details>

<details>
<summary><strong>Claude Desktop or Cursor</strong></summary>

Merge the `dine` entry into `mcpServers` in `claude_desktop_config.json` (Claude Desktop)
or `.cursor/mcp.json` (Cursor). Keep any other servers you already use.

```json
{
  "mcpServers": {
    "dine": {
      "command": "uvx",
      "args": ["dine-mcp", "--transport", "stdio"]
    }
  }
}
```

</details>

<details>
<summary><strong>VS Code (POSIX shell with the code command)</strong></summary>

```sh
code --add-mcp '{"name":"dine","command":"uvx","args":["dine-mcp","--transport","stdio"]}'
```

</details>

Restart the client if needed. If it cannot find `uvx`, use the full path to the executable.

### Check your first table

Replace the bracketed text with a restaurant you know.

> Check [restaurant] in [neighbourhood, city, country] for two next Saturday
> between 6 and 8 pm. Give me the bookable time closest to 7:30 pm and its booking link.

Dine uses Google Maps to match the name and find booking links. If several branches
match, choose one. If the listing lacks a booking link or the lookup fails, paste
the restaurant’s SevenRooms, TableCheck or ResDiary URL with the same request.

<details>
<summary><strong>Use the CLI without an assistant</strong></summary>

In a POSIX shell, paste a supported booking URL when prompted. Copy the returned
`venue_id` for the correct restaurant into the second step. If `venues` is empty,
read the `note` and check the booking site and URL before continuing.

```sh
printf 'Booking URL: '
read -r url
uvx dine-mcp find --url "$url"
```

```sh
printf 'Venue ID: '
read -r venue
printf 'Future date (YYYY-MM-DD): '
read -r day
uvx dine-mcp check "$venue" --date "$day" --from-time 18:00 --to-time 20:00 --preferred-time 19:30 --party 2
```

</details>

## What the results mean

- Times are local to the restaurant. Check the observation time and distinguish
  **bookable** slots from requests that need restaurant approval.
- With a preferred time, Dine keeps the closest bookable match for each restaurant
  and booking site, even in a shortened result. Ties go to the earlier table.
- Use the link for the **specific time** you want. A general restaurant link may
  open at the start of the search window.
- A missing result can mean the date has yet to open or the provider couldn't be
  checked. Unchecked dates remain unknown.
- Compare up to five venues over up to seven days per call. If a search needs more
  than 20 provider requests, narrow the dates, hours or venue list.

## Compare several dates

> Can we get closer to 7:30 if we include Saturday and Sunday?

In this fictional example, Garden Room has a **7:30 pm Saturday** table and
Harbour Grill has one **Sunday at 7:30 pm**.

![Optional MCP Apps grid showing bookable times for four at three fictional restaurants from Friday to Sunday](https://raw.githubusercontent.com/benjamin-di/dine-mcp-server/v2.1.3/docs/availability.png)

The [optional grid](https://github.com/benjamin-di/dine-mcp-server/blob/main/docs/SERVER.md#optional-availability-grid)
requires an MCP Apps client and `DINE_APPS=1`. **Open booking page** takes you to
the restaurant’s booking site, where you choose the time. The times in the grid
are labels. Text results work without the grid.

## Supported booking sites

Run `uvx dine-mcp status` to inspect provider settings without contacting booking sites.
These three sites are enabled by default.

- **SevenRooms** distinguishes bookable times from requests and can flag a card requirement.
- **TableCheck** shows available times but doesn’t publish when new dates open.
- **ResDiary** can include seating areas with available times.

Coverage depends on the restaurant’s booking system. Other venues may return only a
booking page, website or contact details.

<details>
<summary>All providers, countries and verification dates</summary>

Experimental providers are off by default. Listing mode offers discovery or links only.

<!-- providers:start -->
| Provider | Countries | Mode | Maturity | Last verified live |
|---|---|---|---|---|
| CatchTable (Korea) | KR | listing | experimental | unverified |
| Formitable (Zenchef) | NL, BE, FR, DE, GB | public | experimental | unverified |
| ResDiary | GB, IE, AU, NZ, AE, SG, HK, MY, ZA | public | beta | 2026-10-29 |
| SevenRooms | HK, GB, US, AE, AU, SG, IE, CA | public | beta | 2026-10-29 |
| Tabelog | JP | listing | experimental | unverified |
| TableCheck | JP, HK, SG, KR, TW, TH, AU, GB, US | public | beta | 2026-10-29 |
| Zenchef | FR, NL, BE, GB, DE, CH, ES, IT | public | experimental | unverified |
<!-- providers:end -->

</details>

## Responsible use

Dine is unofficial and independent of Google and the booking providers. Their terms
restrict automated access. Use it for personal, low-volume checks at your own risk.
Name searches use [Google Maps MCP](https://pypi.org/project/google-maps-keyless-mcp/).
See [permissions and data sharing](https://github.com/benjamin-di/dine-mcp-server/blob/main/docs/PERMISSIONS.md)
for what Dine sends and stores.

## Tools

| Tool | Purpose |
|---|---|
| `dine_find_venue(...)` | Match a name, booking URL or Google place ID to a restaurant. |
| `dine_get_venue(...)` | Inspect booking rules, opening hours and contact options. |
| `dine_check_availability(...)` | Compare slots, coverage and booking links. |
| `dine_status(...)` | Inspect provider settings, budgets and pauses. |

## Documentation

- [Tool guide and Python example](https://github.com/benjamin-di/dine-mcp-server/blob/main/docs/USAGE.md) · [Interface reference](https://github.com/benjamin-di/dine-mcp-server/blob/main/docs/reference.md)
- [Provider details](https://github.com/benjamin-di/dine-mcp-server/blob/main/docs/PROVIDERS.md) · [Server setup and Docker](https://github.com/benjamin-di/dine-mcp-server/blob/main/docs/SERVER.md)
- [Architecture](https://github.com/benjamin-di/dine-mcp-server/blob/main/docs/ARCHITECTURE.md) · [Verification](https://github.com/benjamin-di/dine-mcp-server/blob/main/docs/VERIFICATION.md) · [Contributing](https://github.com/benjamin-di/dine-mcp-server/blob/main/CONTRIBUTING.md)
- [Latest release](https://github.com/benjamin-di/dine-mcp-server/releases/latest) · [Changelog](https://github.com/benjamin-di/dine-mcp-server/blob/main/CHANGELOG.md) · [Roadmap](https://github.com/benjamin-di/dine-mcp-server/blob/main/docs/ROADMAP.md)

Apache-2.0 · [Credits](https://github.com/benjamin-di/dine-mcp-server/blob/main/NOTICE)
