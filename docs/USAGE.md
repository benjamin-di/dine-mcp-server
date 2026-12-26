# Using Dine MCP

## Tools

| Tool | What it does |
|---|---|
| `dine_find_venue(name, area, country \| url \| google_place_id, limit)` | Identifies one restaurant and its booking channels. Ambiguous names return candidates with their Google place ids, never a guess. A booking link is only matched against known providers, never fetched. |
| `dine_get_venue(venue_id)` | The venue in full: each provider's booking rules (days ahead, party size limits), booking links, opening hours. |
| `dine_check_availability(venue_ids ≤5, date_from, date_to ≤7 days, time_from, time_to, party_size, kinds, response_format, preferred_time)` | One result per venue and channel: slots in the venue's time zone, coverage, `observed_at`, the booking link and `bookable_via` (`link`, `phone`, `contact`, or `null` when the booking page cannot take the booking and no contact is known). Where the provider's page takes a time, each slot has its own link at that date, time and party size; you still pick the slot there and enter your details (and a card if `requires_card`). |
| `dine_status(check=false)` | Providers, budgets and pauses, and 90-day booking signals per provider (venues seen with card-free slots, card-only slots or a bot check; no people). Optional paced canaries share a durable 15-minute cooldown. |

All tools are read-only. Every result also comes as short text for clients that show only text.

To check a restaurant, resolve it with `dine_find_venue`, then call `dine_check_availability`.
Ask for missing dates and diner count first, and state the time window used (the API defaults
to 17:00–22:30). `dine_status` diagnoses the service; it does not check a restaurant's tables.
Failed requests and unchecked dates mean unknown availability, never evidence that it is sold out.

**Statuses** (per venue and channel): `ok`, `none_available`, `not_yet_open` (the dates are not
released yet; `opens_at` when known), `party_too_small` (with `min_party`) or
`party_too_large` (with the venue's online maximum and its
contact), `closed`, `contact_only`, `unsupported` (a booking system dine-mcp does not read; the
link is given), `blocked` / `rate_limited` (the provider asked us to slow down), `unavailable`,
`unknown_venue`, `skipped_deadline`. One provider failing never fails the call.

**Limits:** at most 5 venues and 7 days per availability call. Plans estimated above 20 provider
requests are refused with `too_broad`; actual dispatches, including redirects, share the same cap.
Find, get and check share a 30-second end-to-end deadline across lookup, planning and provider work.
Completed batches survive later errors and deadlines; omitted dates remain unknown, never evidence
of no availability. Observations are cached for two minutes. TableCheck reuse requires the same
time window; older observations returned during pushback are labelled with their original time.
Progress notifications are supported over stdio; stateless JSON HTTP returns the completed result.

**Errors** are tool results with `isError` whose text is
`{"error": {"code", "retryable", "retry_after_seconds", "action", "next_step"}}`.

## Find the closest table

For dinner between 7 and 9 pm, pass `time_from="19:00"`, `time_to="21:00"` and
`preferred_time="19:30"` (CLI `--preferred-time 19:30`). Use local `HH:MM` inside
the window, including the part after midnight for an overnight search.

Dine considers all observed bookable slots across the requested dates for each venue
and channel before shortening the list to six slots per calendar day. The earliest
slot wins a tie. Changing the preference alone does not change the provider request
or its cache key. Unchecked dates may still have better options.

With a preference, `query.preferred_time` echoes the target. Each result's
`preferred_slot_index` is a zero-based index into its returned `slots`, or `null`
if no bookable slot was observed. Requests and waitlists never qualify. Without a
preference both fields are omitted. For all observed times when `slots_omitted` is
positive, use `response_format="detailed"` (CLI `--detailed`).

Share the selected slot's `booking_link.url` when present. Text results show this
link for the closest match, or the first returned bookable slot if no preference
was given. A venue page may start at the beginning of the search window. If only
that page is available, tell the diner which date and time to select.

## Python

Install `dine-mcp` in your Python environment. Pass a supported public booking URL and
a future date in the restaurant’s time zone. If the lookup fails, inspect the returned
note before trying another link.

```python
import asyncio
from dine_mcp.composition import build_app


async def check(url, day):
    app = build_app()
    try:
        match = await app.service.find_venue("me", url=url)
        if len(match["venues"]) != 1:
            return match
        venue = match["venues"][0]
        return await app.service.check_availability(
            "me", [venue["venue_id"]], day, party_size=4,
            time_from="19:00", time_to="21:00", preferred_time="19:30", kinds=["bookable"],
        )
    finally:
        await app.aclose()


print(asyncio.run(check(input("Booking URL: "), input("Date (YYYY-MM-DD): "))))
```

The MCP tools follow Semantic Versioning. The Python API may change between releases.
