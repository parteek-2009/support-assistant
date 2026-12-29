"""Verify the Railway UI and deployment logs. The owner signs in personally."""
import json
import os
import re
import shutil
import subprocess
import sys
from urllib.parse import urlsplit
from uuid import UUID

from playwright.sync_api import expect, sync_playwright


def check(page, url):
    page.goto(url + "/sources/example")
    expect(page.get_by_label("Passcode")).to_be_visible()
    page.get_by_role("button", name="Login").click()
    expect(page.get_by_role("alert")).to_have_text("Wrong passcode")
    print("Locked link and wrong passcode verified. Owner, please sign in.", file=sys.stderr)
    with page.expect_response(lambda r: r.url == url + "/" and r.request.is_navigation_request(),
                              timeout=300_000) as opened:
        expect(page.get_by_text("Who are we helping today?")).to_be_visible(timeout=300_000)
    build = str(UUID(opened.value.headers["x-vesper-build"]))
    box = page.get_by_label("Customer message")
    box.fill("Fictional test message")
    expect(box).to_have_value("Fictional test message")
    page.get_by_role("button", name="Log out").click()
    expect(page.get_by_label("Passcode")).to_be_visible()
    page.goto(url + "/sources/example")
    expect(page.get_by_label("Passcode")).to_be_visible()
    return build


def startup_logs(build):
    command = [
        shutil.which("railway") or "railway", "logs", str(UUID(build)),
        "--project", str(UUID(os.environ["VESPER_PROJECT"])),
        "--service", str(UUID(os.environ["VESPER_SERVICE"])),
        "--environment", "production", "--lines", "100", "--filter", "loading",
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=True, timeout=45)
    rows = [line for line in result.stdout.splitlines() if "loading BAAI/" in line]
    model = r"loading BAAI/bge-small-en-v1\.5: "
    if (len(rows) != 2 or not re.fullmatch("before " + model + r"[0-9.]+ MiB", rows[0])
            or not re.fullmatch("after " + model + r"384 dimensions, [0-9.]+ MiB", rows[1])):
        raise SystemExit("Expected a single 384-dimensional load in Railway logs.")
    return rows


if __name__ == "__main__":
    origin = os.getenv("VESPER_URL", "").rstrip("/")
    parsed = urlsplit(origin)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.netloc != parsed.hostname
            or not parsed.hostname.endswith(".up.railway.app") or parsed.path or parsed.query or parsed.fragment):
        raise SystemExit("Set VESPER_URL to the deployed Railway HTTPS origin.")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=False)
        build = check(browser.new_page(), origin)
        browser.close()
    print(json.dumps({
        "environment": "Railway",
        "endpoint": origin,
        "build": build,
        "source_hash": os.environ.get("GENESIS_SOURCE_HASH"),
        "memory": startup_logs(build),
    }))
