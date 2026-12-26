# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright==1.66.1"]
# ///
"""Capture the bundled grid offline with fictional data, excluding the build footer.

uv run --no-project --with playwright==1.66.1 playwright install chromium --only-shell
uv run tools/ui/screenshot.py
"""

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DAYS = ["2027-01-08", "2027-01-09", "2027-01-10"]


def venue(name, channel, times):
    return {
        "venue_name": name,
        "channel": channel,
        "status": "ok",
        "time_zone": "Asia/Singapore",
        "observed_at": "2027-01-04T08:10:00Z",
        "served_from": "cache",
        "coverage": {"dates_checked": DAYS},
        "booking_link": {"url": f"https://www.example.com/{channel}"},
        "slots": [
            {"start": f"{day}T{time}:00+08:00", "kind": "bookable"}
            for day, evening in zip(DAYS, times, strict=True)
            for time in evening
        ],
    }


result = {
    "query": {"party_size": 4, "date_from": DAYS[0], "date_to": DAYS[-1], "time_from": "19:00", "time_to": "21:00"},
    "results": [
        venue("Harbour Grill", "sevenrooms", [["19:15", "20:30"], ["20:15"], ["19:30", "20:00"]]),
        venue("Garden Room", "resdiary", [["19:00", "19:45", "20:15"], ["19:30", "20:30"], []]),
        venue("Cedar Kitchen", "tablecheck", [[], ["19:15", "19:45"], ["20:00"]]),
    ],
}

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(
        viewport={"width": 804, "height": 900}, device_scale_factor=2, offline=True, color_scheme="light"
    )
    page.set_content('<iframe style="position:fixed;inset:0;width:100%;height:100%;border:0"></iframe>')
    page.evaluate(
        """([html, result]) => {
            const frame = document.querySelector('iframe');
            window.onmessage = ({source, data}) => {
                if (source !== frame.contentWindow) return;
                if (data.method === 'ui/initialize') {
                    source.postMessage({jsonrpc: '2.0', id: data.id, result: {
                        protocolVersion: '2026-01-26', hostInfo: {name: 'Example', version: '1'},
                        hostCapabilities: {openLinks: {}}, hostContext: {theme: 'light'}
                    }}, '*');
                } else if (data.method === 'ui/notifications/initialized') {
                    source.postMessage({jsonrpc: '2.0', method: 'ui/notifications/tool-result',
                        params: {content: [], structuredContent: result}}, '*');
                }
            };
            frame.srcdoc = html;
        }""",
        [(ROOT / "src/dine_mcp/ui/availability.html").read_text(), result],
    )
    app = page.frame_locator("iframe")
    app.locator("tbody tr").nth(2).wait_for(timeout=5000)
    app.locator("#kind").select_option("bookable")
    grid = app.locator("#grid")
    assert grid.evaluate("el => el.scrollWidth === el.clientWidth")
    assert grid.locator(".slot").count() == sum(len(row["slots"]) for row in result["results"])
    box = grid.bounding_box()
    page.screenshot(
        path=ROOT / "docs/availability.png",
        clip={
            "x": 0,
            "y": 0,
            "width": 804,
            "height": box["y"] + box["height"] + 18,
        },
    )
    browser.close()
