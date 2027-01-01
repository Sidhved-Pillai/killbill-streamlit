"""Open KillBill's public page and wake Streamlit if prompted."""
import time

from playwright.sync_api import Error, sync_playwright

URL = "https://killbill-app.streamlit.app/"


def wake(page, timeout=300):
    response = page.goto(URL, wait_until="domcontentloaded", timeout=60_000)
    if response and response.status >= 400:
        raise RuntimeError(f"KillBill returned HTTP {response.status}.")

    deadline = time.monotonic() + timeout
    wake_requested = False
    while time.monotonic() < deadline:
        for frame in page.frames:
            try:
                if frame.get_by_role("heading", name="Temporarily Disabled", exact=True).is_visible():
                    print("::notice::KillBill maintenance screen is ready.", flush=True)
                    return
                if frame.get_by_label("Enter the member access code to continue", exact=True).is_visible():
                    print("KillBill member login is ready.", flush=True)
                    return
                if frame.get_by_test_id("stFileUploader").is_visible():
                    print("KillBill bill uploader is ready.", flush=True)
                    return
                button = frame.get_by_role("button", name="Yes, get this app back up!", exact=True)
                if button.is_visible() and button.is_enabled():
                    button.click(timeout=5_000)
                    wake_requested = True
                    print("Requested Streamlit wake-up.", flush=True)
            except Error:
                # Streamlit can replace its frames while the app starts.
                continue
        page.wait_for_timeout(3_000)
    raise RuntimeError(f"KillBill did not display a ready screen (wake requested: {wake_requested}).")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            wake(browser.new_page())
        finally:
            browser.close()
