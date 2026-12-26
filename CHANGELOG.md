# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html) over the tool surface.

## [3.0.0] - 2026-12-26

_Version policy: Changes to MCP server instructions and the optional Apps discovery profile require a major release. Existing tool calls remain valid._

### Changed

- Refresh MCP instructions and the Apps profile to explain preferred times and slot links. Clients that match discovery metadata exactly should refresh it.
- Text results replace the generic `Book:` label with a time and booking link or a labelled venue page. Programs parsing prose should use the selected slot’s structured `booking_link` instead.

### Added

- Ask `dine_check_availability` for a preferred local time with `preferred_time` (CLI `check --preferred-time`). Even short results keep the closest observed bookable table for each venue and channel. With a preference, `preferred_slot_index` identifies that slot or is null if none qualifies.

### Fixed

- Open supported booking pages at the time shown in the text result, with the selected date and party size.

### Upgrade

- Action required: refresh pinned discovery snapshots and update any parsers of the old text label. Other MCP and CLI clients can upgrade directly from any 2.x release, including skipped versions. No configuration, dependency or storage migration is needed.
- Rollback: compatible with 2.1.3. Reinstall that version, refresh discovery and omit `preferred_time` and `--preferred-time`. The old version lacks the index and can omit the preferred slot. No data restore is needed.

## [2.1.3] - 2026-12-26

### Changed

- Start with a one-line version check. Keep provider diagnostics separate from setup.
- Show the optional MCP Apps grid comparing three fictional restaurants over a weekend. The screenshot can be regenerated offline with the bundled view.

### Upgrade

- Action required: none.
- Rollback: compatible with 2.1.2. No runtime, configuration or storage changes.

## [2.1.2] - 2026-12-26

### Fixed

- Name searches now use the same booking links on first and repeat checks. Place details take precedence. A matching search result can supply missing links without extending the life of cached details.
- A late lookup preserves fresh details saved by another client. Conflicting Google place IDs prompt clarification.
- Show how to compare restaurants by name, use booking links as a fallback and expand setup instructions for each client.

### Upgrade

- Action required: none.
- Rollback: compatible with 2.1.1. Existing cached links keep their original expiry. No storage or configuration changes.

## [2.1.1] - 2026-12-26

### Fixed

- Replace the expired availability example and stale setup instructions. Show how to connect a client, compare restaurants and interpret incomplete results.
- Separate server configuration from the quick start and align the Compose example with this release.

### Upgrade

- Action required: none.
- Rollback: compatible with 2.1.0. No application code changes.

## [2.1.0] - 2026-12-23

### Added

- Each slot now has its own `booking_link` at that slot's date, time and party size for SevenRooms, TableCheck and ResDiary. You still pick the slot and enter your details (and a card where `requires_card`) on the provider page.
- Results gain `bookable_via` (`link`, `phone`, `contact` or null), saying whether to book through the booking page, by phone or through another contact. Text results name the contact when the page cannot take the booking (for example, a party too large to book online).
- `dine_status` shows 90-day booking signals per provider: how many venues seen live with bookable slots had card-free slots, only card-guaranteed slots or a bot check, and for how many that is unknown (only SevenRooms reports cards and bot checks). Only the provider venue reference, these flags and the UTC day are stored; no person, query, slot or exact time. See `docs/PERMISSIONS.md`.

### Upgrade

- Action required: none. The state database gains a `booking_signals` table on first start.
- Rollback: compatible with 2.0.4, which ignores the new table.

## [2.0.4] - 2026-12-23

### Changed

- Update the public mirror's GitHub Actions (`actions/checkout` 7.0.1, `astral-sh/setup-uv` 10.4.0, `actions/setup-node` 7.1.0), pinned to their tag commits.

### Fixed

- Reuse cached venue metadata when a booking link uses a mixed-case reference. SevenRooms reports its own lower-case key, so such venues refetched their metadata on every availability check and planning ignored their cached party-size and booking-window rules.
- Spread the six concise slots per day evenly across the requested window instead of keeping the earliest six, so an 18:00-21:30 search no longer shows only 18:00-19:15.

### Upgrade

- Action required: none.
- Rollback: compatible with 2.0.3.

## [2.0.3] - 2026-12-23

### Security

- Update `filelock` (4.3 or later is now required), `dnspython`, `opentelemetry-api` and `pydantic-settings` to versions with published security fixes.
- Update the development tools `vite`, `cross-spawn`, `hono` and `@hono/node-server`, and rebuild the availability app with them.

### Upgrade

- Action required: none.
- Rollback: compatible with 2.0.2.

## [2.0.2] - 2026-11-26

### Fixed

- Bump patch version to `2.0.2` to publish a fresh immutable container image tag and public mirror release.

### Upgrade

- Action required: none.
- Rollback: compatible with 2.0.0.

## [2.0.1] - 2026-11-26

### Fixed

- Clean `CHANGELOG.md` export-scan finding and run offline `publish-public --check-head` in `make check`.

### Upgrade

- Action required: none.
- Rollback: compatible with 2.0.0.

## [2.0.0] - 2026-11-24

### Changed

- **Breaking:** Trim MCP server `INSTRUCTIONS` (~1.5 KB to ~0.6 KB) and refresh `surface.json` (`instructions`/`profiles` changed) while preserving read-only boundaries, missing date/party-size clarification, candidate disambiguation, and availability state semantics.
- Contracts & callers: MCP `initialize` `instructions` text shortened for Our MCP (`/all/mcp`) and `/dine/mcp` clients; tool names, input/output schemas, annotations, HTTP routes, and configuration/environment contracts are unchanged.
- Dependencies & starting points: upgrades cleanly in place from any `1.0.x` or `0.3.x` installation with no external dependency or gateway config changes.

### Upgrade

- Action required: none (stateless read-only server; no configuration, credential, or persistent data migrations).
- Rollback: compatible with 1.0.0; stateless read-only server with no persistent state or recovery limits.

## [1.0.0] - 2026-11-23

### Changed

- **Breaking:** Simplify advertised MCP tool input schemas for `dine_check_availability` and `dine_find_venue` (`apps` profile) by stripping Pydantic titles and null-union `anyOf` branches; callers validating strictly against `inputSchema` should omit optional parameters rather than passing explicit JSON `null` (server-side Python signatures still accept `None` / omitted arguments).
- Remove imperative prompt-steering text from `dine_check_availability`.
- Migrate CI checks and image promotion to native Jenkins `fleetPipeline` with `mainCandidate`.

### Upgrade

- Action required: none (any 0.3.x deployment upgrades in place; stateless read-only server with no configuration, credential, or persistent data migrations).
- Rollback: compatible with 0.3.0; stateless read-only server with no persistent state or schema migration limits recovery.

## [0.3.0] - 2026-11-08

### Added

- Show the installed application build in the availability grid footer and retained JSON logs, including startup diagnostics; verify embedded version and source revision in image acceptance.

### Fixed

- Keep operator command failures visible even when diagnostic logging is filtered.
- Preserve enclosing Rich console capture and recording while attributing diagnostics, and retain native sink-error handling and terminal rendering.

### Upgrade

- Action required: none; existing configuration and state remain compatible.
- Rollback: compatible with 0.2.10.

## [0.2.10] - 2026-11-02

_Security: first public release carrying the 0.2.9 patched dependencies and fixes; 0.2.7 to 0.2.9 were not published publicly._

### Security

- Publish the 0.2.9 requirement on FastMCP 4.1.4 and Maps 0.6.2 in the public package, resolving component authorization and OAuth issuer-binding advisories for public installations.

### Changed

- Describe only implementation and public qualification work in the roadmap.

### Upgrade

- Action required: upgrade to 0.2.10 for patched dependencies; no configuration migration.
- Rollback: compatible with 0.2.9; rolling back to 0.2.6 restores its affected FastMCP dependency.

## [0.2.9] - 2026-10-31

_Security: patched dependencies and availability fixes; 0.2.7 and 0.2.8 were not published publicly._

### Security

- Publish dependency security floors in wheel and source-distribution metadata so unlocked installations retain the patched minimum versions.
- Require FastMCP 4.1.4 and Maps 0.6.2 to resolve component authorization and OAuth issuer-binding advisories.

### Changed

- Publish the tested wheel and source distribution once and require the complete anonymous PyPI file set to match before MCP Registry publication.

### Fixed

- Count expired venue metadata in request estimates even when the availability calendar is cached, refusing over-budget calls before dispatch.
- Retain cached observations when a deadline interrupts venue metadata, queued checks or planning.
- Preserve provider caveats for partial and empty observations, including cached fallback after pushback.
- Preserve TableCheck timestamp precision instead of rounding slots into an exact-minute search.

### Upgrade

- Action required: upgrade to 0.2.9 for patched dependencies; no configuration migration.
- Rollback: compatible with 0.2.8; rolling back to 0.2.6 restores its affected FastMCP dependency.

## [0.2.8] - 2026-10-31

_Not published publicly: superseded by 0.2.9 before delivery._

### Security

- Require FastMCP 4.1.4 and Maps 0.6.2 to resolve component authorization and OAuth issuer-binding advisories.

### Changed

- Publish the tested wheel and source distribution once and require the complete anonymous PyPI file set to match before MCP Registry publication.

### Fixed

- Retain cached observations when a deadline interrupts venue metadata, queued checks or planning.
- Preserve provider caveats for partial and empty observations, including cached fallback after pushback.
- Preserve TableCheck timestamp precision instead of rounding slots into an exact-minute search.

### Upgrade

- Action required: upgrade to 0.2.8 for patched dependencies; no configuration migration.
- Rollback: data-compatible with 0.2.6, but restores its affected FastMCP dependency.

## [0.2.7] - 2026-10-31

_Not published publicly: export validation failed; use 0.2.8._

### Security

- Require FastMCP 4.1.4 and Maps 0.6.2 to resolve component authorization and OAuth issuer-binding advisories.

### Changed

- Publish the tested wheel and source distribution once and require the complete anonymous PyPI file set to match before MCP Registry publication.

### Fixed

- Retain cached observations when a deadline interrupts venue metadata, queued checks or planning.
- Preserve provider caveats for partial and empty observations, including cached fallback after pushback.
- Preserve TableCheck timestamp precision instead of rounding slots into an exact-minute search.

### Upgrade

- Action required: upgrade to 0.2.7 for patched dependencies; no configuration migration.
- Rollback: data-compatible with 0.2.6, but restores its affected FastMCP dependency.

## [0.2.6] - 2026-10-31

_Version 0.2.5 was not published after container qualification failed; this release includes its availability fix._

### Fixed

- Check SevenRooms two-day remainders and cache gaps with supported single-day requests and matching request budgets.

### Upgrade

- Action required: none.
- Rollback: compatible with 0.2.4 and 0.2.5.

## [0.2.5] - 2026-10-31

_Not published: container qualification failed; use 0.2.6._

### Fixed

- Split SevenRooms two-day ranges into supported single-day requests, including remainders created by cached or closed dates.
- Estimate request costs from the same range plan used for dispatch, preserving budgets and exact requested coverage.

### Upgrade

- Action required: none.
- Rollback: compatible with 0.2.4.

## [0.2.4] - 2026-10-31

### Fixed

- Report SevenRooms request rejections as `unavailable`, preserving unchecked dates and any earlier completed observations.
- Describe provider failures without claiming a venue disappeared.
- Ask for missing dates and diner count in `dine_check_availability` guidance and direct `dine_status` callers to the restaurant availability tools.

### Upgrade

- Action required: none.
- Rollback: compatible with 0.2.3.

## [0.2.3]

### Fixed

- Compressed provider responses are decoded once, preserving decoded body limits, retry headers
  and refusal classification instead of returning unavailable for valid gzip responses.

## [0.2.2]

### Fixed

- Region documentation uses ISO country codes consistently with the provider definitions.

## [0.2.1]

### Fixed

- Default provider adapters reject ambiguous/nonexistent local DST times and malformed calendar
  data without reporting false inventory or complete negative coverage; valid partial slots survive.
- TableCheck requires boolean availability states and keeps timestamps within their calendar day.
- Provider clock parsing and CLI/Python query validation no longer silently truncate unsupported times.
- Invalid or ambiguous booking release clocks remain unknown instead of failing the venue check.
- Signed-in provider guidance no longer suggests an unimplemented connection tool.
- PyPI and MCP Registry publication require successful checks of the same tagged source.
- The standalone Compose default selects the current version.
- File locking uses the patched Filelock 4.2.1 security floor.
- The partial-batch deadline regression expires the service timeout after the later dispatch starts,
  avoiding a race with worker scheduling.

## [0.2.0]

Initial availability-only release. Public distribution is pending.

### Added

- Tools `dine_find_venue`, `dine_get_venue`, `dine_check_availability` and `dine_status`.
- Providers SevenRooms, TableCheck and ResDiary (public guest widgets, no account).
- Experimental Zenchef and Formitable guest reads, and listing-only Tabelog/Korean CatchTable
  discovery. All four additions default off and have no live acceptance claim.
- Minimum-party preflight and `party_too_small`/`min_party` output with contact and booking link.
- Optional MCP Apps grid, local filters, bounded CSP, bundled dependency notices and offline SDK tests.
- Bounded provider-search fallback for empty and unavailable place-source results, plus Korea configuration.
- Venue identity and booking-provider detection from Google Maps through
  [google-maps-keyless-mcp](https://pypi.org/project/google-maps-keyless-mcp/).
- Regions SG, JP, GB and AU; curated venue facts; operator overrides.
- Gateway, standalone multi-user and single-user HTTP modes; stdio.
- MCP Registry metadata and package ownership marker; public issue forms and dependency updates.

### Fixed

- Explicit empty slot-kind filters are refused at the MCP boundary.
- Evaluation dates follow each venue's time zone across the Singapore/Tokyo midnight boundary.

- Coverage-aware TableCheck caching, honest missing dates and retained partial batches/slots.
- Per-dispatch budgets and redirect pacing; queued breaker checks and bounded Retry-After.
- End-to-end deadlines, complete venue disable guards and expiring Google-derived channels.
- Strict configurable HTTP authority/body protection and streamed provider response limits.
- First-contact gateway records and provider DNS address filtering.
- Clarification before selecting ambiguous venues across countries; caller location is insufficient.
- Single-time TableCheck queries use one anchor; unreleased-date caveats survive live/cache results.
- Cached booking rules avoid false budget refusals; missing-coverage warnings retain provider notes.
- Expired dispatch budgets report `skipped_deadline` while retaining completed observations.
- Verified provider channels survive Google expiry/refresh; sparse search rows preserve place details.
- Bounded metadata caching, isolated adapter failures, strict booking-link parsing and malformed-hours fallback.
- Venue-local timestamp parsing and refusal of ambiguous slots when no time zone is known.
- Website discovery rechecks source ownership, preserves the original expiry and bounds lock waits.
- Standalone token writes are serialized and atomic; duplicate token identities and excess users are refused.

### Added — hardening

- Optional `dine_status(check=false)` canaries, CLI `status --check`, persistent cooldown and
  operator drift probes; default status and health remain offline.
- Fair scheduling, joined completion logs, trace metadata and stdio progress notifications.
- Explicit closed-day shortcuts, generated provider matrix, hardened Compose example and OCI version.
- Offline real transport regressions and pinned Inspector/generic conformance qualification.
- Model scenarios for non-Latin names, cross-country ambiguity, messaging contact, partial
  pushback and overnight time zones; explicit model selection and failing evaluation exit codes.
- Packaged-container qualification using temporary images and isolated stdio/HTTP runtimes.
- Opt-in source-owned website widget discovery, with expiring provisional channels, bounded
  credential-free reads, SSRF protections and directory fallback; no JavaScript or crawling.

[0.2.4]: https://github.com/benjamin-di/dine-mcp-server/releases/tag/v0.2.4

[0.2.5]: https://github.com/benjamin-di/dine-mcp-server/releases/tag/v0.2.5

[0.2.6]: https://github.com/benjamin-di/dine-mcp-server/releases/tag/v0.2.6

[0.2.7]: https://github.com/benjamin-di/dine-mcp-server/releases/tag/v0.2.7

[0.2.9]: https://github.com/benjamin-di/dine-mcp-server/releases/tag/v0.2.9
[0.2.8]: https://github.com/benjamin-di/dine-mcp-server/releases/tag/v0.2.8
