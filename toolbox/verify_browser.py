"""Exercise the actual review page in Chrome."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from .verify import Workspace, first_output, integrated, process


def sign_in(page, url, token, actor):
    page.goto(url)
    page.locator("#token").fill(token)
    page.locator("#signin button").click()
    expect(page.locator("#session")).to_contain_text(f"Signed in as {actor}")


def record_in_chrome(browser, url, tokens, work_id, edit, screenshot):
    alice = browser.new_page(viewport={"width": 390, "height": 844})
    sign_in(alice, url, tokens["alice"], "alice")
    alice.locator(f'button[data-work-id="{work_id}"]').click()
    expect(alice.locator("#work-detail")).to_contain_text(edit["proposal"])
    assert alice.evaluate("document.documentElement.scrollWidth === innerWidth")
    if screenshot:
        screenshot.parent.mkdir(parents=True, exist_ok=True)
        alice.screenshot(path=str(screenshot), full_page=True)
    alice.locator("#decision").select_option("edit")
    alice.locator("#edited").fill(edit["edited"])
    alice.locator("#lesson").fill(edit["lesson"])
    alice.get_by_role("button", name="Record decision").click()
    expect(alice.locator("#message")).to_contain_text("Decision recorded")
    expect(alice.locator("#lesson-list")).to_contain_text(edit["lesson"])

    team = browser.new_page(viewport={"width": 390, "height": 844})
    sign_in(team, url, tokens["team"], "team")
    team.locator(f'button[data-work-id="{work_id}"]').click()
    detail = team.locator("#work-detail")
    expect(detail).to_contain_text(work_id)
    expect(detail).not_to_contain_text("Marsh Observatory")
    expect(detail).not_to_contain_text(edit["proposal"])
    expect(team.locator("#review-form")).to_have_count(0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshot", type=Path)
    parser.add_argument("--live", action="store_true", help="Run the whole workflow with Codex and a Chrome review")
    parser.add_argument("--report", type=Path, help="Save the synthetic evidence for the live workflow")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="persistent-browser-") as directory, sync_playwright() as playwright:
        workspace = Workspace(Path(directory))
        browser = playwright.chromium.launch(channel="chrome")
        if args.live:
            def review(url, tokens, work_id, edit):
                record_in_chrome(browser, url, tokens, work_id, edit, args.screenshot)
            result = integrated(workspace, live=True, browser_review=review)
            if args.report:
                args.report.parent.mkdir(parents=True, exist_ok=True)
                args.report.write_text(json.dumps(result, indent=2) + "\n")
            print("Chrome and the subscribed Codex worker completed the same persistent-agent journey.")
            return
        work_id = workspace.queue("chrome-intake")
        workspace.cli("worker", "--once", "--reference")
        proposal = workspace.show(work_id)["proposal"]
        with process([*workspace.command, "serve", "--port", "0"]) as server:
            url = first_output(server)["url"]
            edit = {
                "proposal": proposal["id"],
                "edited": "Hi Pip,\n\nI can sketch how to compare two document extraction runs.",
                "lesson": "Offer a concise comparison without promising a product feature.",
            }
            record_in_chrome(browser, url, workspace.tokens, work_id, edit, args.screenshot)
            saved = workspace.show(work_id)
            assert saved["review"]["proposal"] == proposal["id"]
            assert saved["review"]["decision"] == "edit"
            assert saved["trace"][-1]["actor"] == "alice" and saved["trace"][-1]["surface"] == "browser"

            browser.close()
    print("Chrome verified a mobile-width edit, shared work ID, and redacted team view.")


if __name__ == "__main__":
    main()
