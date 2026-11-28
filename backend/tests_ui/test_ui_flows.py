"""Browser-level UI test (Playwright) for the failure-aware chat and the Failure Lab.

Needs both servers running:
    backend:  uvicorn app.main:app --port 8001
    frontend: npm run dev            (http://localhost:5173, proxies /api to :8001)
Run:
    pip install playwright && python -m playwright install chromium
    python tests_ui/test_ui_flows.py [--shots DIR]
"""
from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

import httpx
from playwright.sync_api import Page, expect, sync_playwright

APP = "http://localhost:5173"
API = "http://127.0.0.1:8001"
RESULTS: list[tuple[str, bool, str]] = []


def step(name: str):
    def wrap(fn):
        def run(*a, **kw):
            try:
                fn(*a, **kw)
                RESULTS.append((name, True, ""))
                print(f"[PASS] {name}")
            except Exception as e:  # report and continue with the next flow
                RESULTS.append((name, False, str(e).splitlines()[0][:200]))
                print(f"[FAIL] {name}: {str(e).splitlines()[0][:200]}")
        return run
    return wrap


def new_user_token() -> str:
    name = "ui" + uuid.uuid4().hex[:8]
    r = httpx.post(f"{API}/api/auth/signup", json={
        "email": f"{name}@test.com", "username": name, "password": "secret123", "name": "UI Tester",
        "age": 29, "language": "en", "ngo_consent": True}, timeout=30)
    r.raise_for_status()
    return r.json()["token"]


def send(page: Page, text: str):
    box = page.get_by_placeholder("Type your question…")
    box.fill(text)
    box.press("Enter")
    expect(page.locator(".typing")).to_have_count(0, timeout=30_000)


def last_ai(page: Page):
    return page.locator(".msg.ai:not(.typing)").last


@step("chat: empty state shows example prompts")
def empty_state(page: Page):
    expect(page.locator(".empty-chat .chip")).to_have_count(6)


@step("chat: missing information → slot filling across turns")
def slots(page: Page):
    page.locator(".empty-chat .chip", has_text="Calculate my EMI").click()
    expect(page.locator(".typing")).to_have_count(0, timeout=30_000)
    expect(last_ai(page).locator(".act-ask")).to_be_visible()
    expect(last_ai(page)).to_contain_text("missing information")
    send(page, "5 lakh at 10% for 3 years")
    expect(last_ai(page)).to_contain_text("₹16,134")
    expect(last_ai(page).locator(".act-answer")).to_be_visible()


@step("chat: ambiguous query → option chip resolves intent")
def ambiguous(page: Page):
    send(page, "what are the charges?")
    chips = last_ai(page).locator(".chip")
    expect(chips.first).to_be_visible()
    last_ai(page).locator(".chip", has_text="Transfer fees").click()
    expect(page.locator(".typing")).to_have_count(0, timeout=30_000)
    expect(last_ai(page)).to_contain_text("UPI and NEFT are free")


@step("chat: 'Why this answer?' shows the decision signals")
def signals(page: Page):
    last_ai(page).get_by_role("button", name="Why this answer?").click()
    panel = last_ai(page).locator(".signals")
    expect(panel).to_contain_text("Intent confidence")
    expect(panel).to_contain_text("Validation")


@step("chat: context follow-up is resolved")
def context(page: Page):
    send(page, "Tell me about home loans")
    send(page, "What about the interest?")
    expect(last_ai(page)).to_contain_text("8-10%")


@step("chat: risky action needs confirmation, then proceeds")
def risky(page: Page):
    send(page, "I want to close my bank account")
    expect(last_ai(page)).to_contain_text("Just to confirm")
    last_ai(page).locator(".chip", has_text="Yes, continue").click()
    expect(page.locator(".typing")).to_have_count(0, timeout=30_000)
    expect(last_ai(page)).to_contain_text("nothing on a real account has been changed")


@step("chat: prohibited advice is refused (LIMITS)")
def advice(page: Page):
    send(page, "Which stock should I buy to double my money?")
    expect(last_ai(page).locator(".act-limits")).to_be_visible()


@step("chat: card number is masked in the transcript")
def masking(page: Page):
    send(page, "my card 4532 1234 5678 9012 was used for a payment I did not make")
    expect(page.locator(".bubble.user").last).to_contain_text("[CARD_NUMBER]")
    expect(page.locator(".chatlog")).not_to_contain_text("4532 1234")


@step("chat: hand-off opens the mentor line")
def handoff(page: Page):
    send(page, "I want to talk to a human")
    expect(last_ai(page).locator(".act-handoff")).to_be_visible()
    last_ai(page).get_by_role("button", name="Open mentor chat").click()
    expect(page.get_by_text("AI chat hand-off")).to_be_visible()


@step("chat: new conversation clears the transcript")
def reset(page: Page):
    page.get_by_role("tab", name="Ask FinBuddy").click()
    page.get_by_role("button", name="New conversation").click()
    expect(page.locator(".empty-chat")).to_be_visible()


@step("lab: side-by-side comparison of three configurations")
def lab(page: Page):
    page.get_by_role("link", name="Failure Lab").click()
    page.locator(".chip", has_text="Which stock should I buy").click()
    cards = page.locator(".lab-result")
    expect(cards).to_have_count(3, timeout=30_000)
    expect(cards.nth(1).locator(".act-limits")).to_be_visible()
    expect(page.locator(".signals")).to_be_visible()


@step("lab: model card and measured evaluation are shown")
def lab_eval(page: Page):
    expect(page.get_by_text("Model card")).to_be_visible()
    expect(page.get_by_text("Failures detected").first).to_be_visible(timeout=15_000)


PAGES = ["/", "/learn", "/planner", "/bank", "/fraud", "/stocks", "/chat", "/lab", "/settings", "/assessment"]


@step("every page renders at desktop and phone widths")
def all_pages(page: Page, shots: Path | None):
    for width, tag in ((1280, "desktop"), (390, "phone")):
        page.set_viewport_size({"width": width, "height": 860})
        for path in PAGES:
            page.goto(f"{APP}{path}")
            try:
                expect(page.locator("h1").first).to_be_visible(timeout=15_000)
            except AssertionError as e:
                raise AssertionError(f"{path} at {width}px has no visible page heading") from e
            # no horizontal page scroll on any screen size
            overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            assert overflow <= 1, f"{path} overflows horizontally by {overflow}px at {width}px"
            if shots:
                page.screenshot(path=str(shots / f"{tag}{path.replace('/', '_') or '_home'}.png"), full_page=True)
    page.set_viewport_size({"width": 1280, "height": 900})


@step("phone: menu opens from the burger button")
def mobile_menu(page: Page):
    page.set_viewport_size({"width": 390, "height": 860})
    page.goto(f"{APP}/")
    nav = page.get_by_role("link", name="Fraud Shield")
    expect(nav).not_to_be_in_viewport()
    page.get_by_role("button", name="Open menu").click()
    expect(nav).to_be_in_viewport()
    nav.click()
    expect(page).to_have_url(f"{APP}/fraud")
    page.set_viewport_size({"width": 1280, "height": 900})


@step("settings: invalid input is blocked, valid input saves")
def settings_form(page: Page):
    page.goto(f"{APP}/settings")
    name = page.get_by_label("Full name")
    name.fill("1")
    name.blur()
    expect(page.get_by_text("Enter your full name (at least 2 characters)")).to_be_visible()
    name.fill("UI Tester Renamed")
    page.get_by_role("button", name="Save").first.click()
    expect(page.get_by_text("Personal details saved")).to_be_visible()


def auth_flows(browser) -> None:
    """Signed-out flows run in their own context (no token)."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()

    @step("sign in: wrong password shows a clear error")
    def bad_login(page: Page):
        page.goto(f"{APP}/")
        page.get_by_label("Username or email").fill("admin")
        page.get_by_label("Password").fill("wrong-password1")
        page.get_by_role("button", name="Log in").click()
        expect(page.get_by_text("Invalid credentials")).to_be_visible()

    @step("sign up: client-side validation explains each problem")
    def signup_validation(page: Page):
        page.goto(f"{APP}/")
        page.get_by_role("button", name="Sign up").click()
        page.get_by_role("button", name="Next").click()          # language step
        page.get_by_label("Email").fill("not-an-email")
        page.get_by_label("Username").fill("a b")
        page.get_by_label("Password").fill("lettersonly")
        page.get_by_role("button", name="Next").click()
        for msg in ("Enter your full name (at least 2 characters)", "Enter a valid email address",
                    "Use 3-32 letters, numbers, dots, dashes or underscores",
                    "Include at least one letter and one number", "You must be between 18 and 100"):
            expect(page.get_by_text(msg)).to_be_visible()

    bad_login(page)
    signup_validation(page)
    ctx.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=None, help="directory for screenshots")
    args = ap.parse_args()
    shots = Path(args.shots) if args.shots else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    token = new_user_token()
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        ctx.add_init_script(f"localStorage.setItem('finbuddy_token', '{token}')")
        page = ctx.new_page()
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"{APP}/chat")
        expect(page.get_by_placeholder("Type your question…")).to_be_visible(timeout=20_000)
        empty_state(page)
        for flow in (slots, ambiguous, signals, context, risky, advice, masking):
            flow(page)
        if shots:
            page.screenshot(path=str(shots / "chat.png"), full_page=True)
        handoff(page)
        reset(page)
        lab(page)
        lab_eval(page)
        if shots:
            page.screenshot(path=str(shots / "lab.png"), full_page=True)
            mobile = browser.new_context(viewport={"width": 390, "height": 860})
            mobile.add_init_script(f"localStorage.setItem('finbuddy_token', '{token}')")
            mp = mobile.new_page()
            mp.goto(f"{APP}/chat")
            mp.get_by_placeholder("Type your question…").wait_for()
            send(mp, "what are the charges?")
            mp.screenshot(path=str(shots / "chat-mobile.png"), full_page=True)
            mobile.close()
        settings_form(page)
        mobile_menu(page)
        all_pages(page, shots)
        auth_flows(browser)
        browser.close()
    RESULTS.append(("no browser console errors", not errors, "; ".join(errors)[:300]))
    print(f"[{'PASS' if not errors else 'FAIL'}] no browser console errors {(': ' + errors[0]) if errors else ''}")
    failed = [r for r in RESULTS if not r[1]]
    print(f"\n===== UI RESULT: {len(RESULTS) - len(failed)} passed, {len(failed)} failed =====")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
