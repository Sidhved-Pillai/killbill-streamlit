"""Wake KillBill using the same browser flow as Project Rolling."""
import time

from playwright.sync_api import Error, sync_playwright

BASE_URL = "https://killbill-app.streamlit.app"
WAKE_ROUTES = (
    "/~/+/component/killbill_install.install/index.html",
    "/~/+/?embed=true",
)


def try_route(page, route):
    response = page.goto(BASE_URL + route, wait_until="domcontentloaded", timeout=30_000)
    if response and response.status >= 400:
        print(f"Wake route {route} returned HTTP {response.status}.")
        return False
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        for frame in page.frames:
            try:
                if frame.get_by_role("heading", name="Upload Your Bisleri Bills", exact=True).is_visible():
                    print("KillBill billing workspace is ready.")
                    return True
                button = frame.get_by_role("button", name="Yes, get this app back up!", exact=True)
                if button.is_visible() and button.is_enabled():
                    button.click(timeout=5_000)
                    print("Requested Streamlit wake-up.")
            except Error:
                # Cloud can replace a frame while the workspace starts.
                continue
        page.wait_for_timeout(3_000)
    return False


def wake(page):
    for route in WAKE_ROUTES:
        try:
            if try_route(page, route):
                return
        except Error as error:
            print(f"Wake route {route} failed ({type(error).__name__}).")
    raise RuntimeError("KillBill workspace did not load on either wake route.")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            wake(browser.new_page())
        finally:
            browser.close()
