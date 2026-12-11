# Run by GitHub Actions: opens the app like a real visitor so it doesn't fall asleep.
import os
import re

from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL") or "https://raj-travel-organizer.streamlit.app"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto(URL, timeout=90000)
    page.wait_for_timeout(15000)          # give the page time to load

    # If the app is asleep, Streamlit shows a wake-up button. Click it.
    button = page.get_by_role("button", name=re.compile("get this app back up", re.I))
    if button.count() > 0:
        print("The app was asleep. Waking it up...")
        button.first.click()
        page.wait_for_timeout(90000)      # wait while the app starts
        print("Done.")
    else:
        print("The app is awake.")
        page.wait_for_timeout(20000)      # stay a little so the visit counts
    browser.close()
