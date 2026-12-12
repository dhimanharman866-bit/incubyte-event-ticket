"""Run against a local migrated demo database with sample events and Vite preview."""

import os
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

out = Path("docs")
out.mkdir(exist_ok=True)
password = uuid4().hex
email = f"{uuid4().hex}@example.com"

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(
        viewport={"width": 1440, "height": 1050}, timezone_id="Asia/Kolkata"
    )
    page.set_default_timeout(6000)

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    def fill(name, value):
        scope = page.locator("dialog") if page.locator("dialog").count() else page
        scope.locator(f'input[name="{name}"]').fill(value)

    def shot(name):
        page.screenshot(path=out / f"{name}.png", full_page=True, animations="disabled")

    def card(name):
        return page.locator("article").filter(has_text=name).first

    def sign_in(address, secret):
        fill("email", address)
        fill("password", secret)
        click("Sign in")

    page.goto("http://127.0.0.1:4173")
    click("Create an account")
    fill("email", email)
    fill("password", password)
    click("Create account")
    card("Midnight Frequencies").wait_for()
    shot("discover")
    assert page.get_by_role("button", name="Sold out").first.is_disabled()
    click("Filters")
    fill("category", "Concert")
    click("Search")
    expect(page.locator("article")).to_have_count(1)
    click("Book")
    fill("tickets", "2")
    click("Confirm")
    page.get_by_text("Booking confirmed").wait_for()
    click("My Bookings")
    page.get_by_text("2 tickets · confirmed").wait_for()
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    shot("tickets")
    click("Cancel")
    click("Confirm")
    page.get_by_text("2 tickets · cancelled").wait_for()
    click("Sign out")
    sign_in(email, password)
    click("My Bookings")
    page.get_by_text("2 tickets · cancelled").wait_for()
    print("PASS customer signup, filters, booking, mobile cancellation, login")
    click("Sign out")
    page.set_viewport_size({"width": 1440, "height": 1050})
    sign_in(os.environ["DEMO_EMAIL"], os.environ["DEMO_PASSWORD"])
    click("New event")
    name = "Sundown Sessions"
    for key, value in {
        "name": name,
        "venue": "The Terrace",
        "category": "Concert",
        "code": uuid4().hex,
        "starts_at": "2099-08-01T18:00",
        "price": "750",
        "seats": "5",
    }.items():
        fill(key, value)
    click("Confirm")
    event = card(name)
    event.get_by_text("Edit event").click()
    fill("venue", "Garden Terrace")
    click("Confirm")
    expect(event).to_contain_text("Garden Terrace")
    event.get_by_text("Add seats").click()
    fill("seats", "7")
    click("Confirm")
    expect(event).to_contain_text("12 seats left")
    shot("admin")
    event.get_by_text("Delete event").click()
    click("Confirm")
    page.get_by_text("Event deleted").wait_for()
    expect(event).to_have_count(0)
    print("PASS admin login, creation, editing, seat addition and deletion")
    browser.close()
