"""Wake KillBill using the same browser flow as Project Rolling."""
import time

from playwright.sync_api import Error, sync_playwright

URL = "https://killbill-app.streamlit.app/~/+/component/killbill_install.install/index.html"


def wake(page):
    page.goto(URL, wait_until="domcontentloaded", timeout=60_000)
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        for frame in page.frames:
            try:
                if frame.get_by_role("heading", name="Upload Your Bisleri Bills", exact=True).is_visible():
                    print("KillBill billing workspace is ready.")
                    return
                button = frame.get_by_role("button", name="Yes, get this app back up!", exact=True)
                if button.is_visible() and button.is_enabled():
                    button.click(timeout=5_000)
                    print("Requested Streamlit wake-up.")
            except Error:
                # Cloud can replace a frame while the workspace starts.
                continue
        page.wait_for_timeout(3_000)
    raise RuntimeError("KillBill workspace did not load in the signed-out browser.")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            wake(browser.new_page())
        finally:
            browser.close()
