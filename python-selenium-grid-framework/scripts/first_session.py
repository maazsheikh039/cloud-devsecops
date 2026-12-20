import sys
from pathlib import Path
from lab_config import BASE_URL, make_driver

url = sys.argv[1] if len(sys.argv) > 1 else BASE_URL
shots_dir = Path(__file__).resolve().parent / "shots"
shots_dir.mkdir(parents=True, exist_ok=True)

driver = make_driver()
try:
    caps = driver.capabilities
    print("Session ID        :", driver.session_id)
    print("Browser           :", caps["browserName"], caps["browserVersion"])
    driver.get(url + "/")
    print("Current URL       :", driver.current_url)
    print("Page title        :", driver.title)
    print("Login form in src :", 'id="login-form"' in driver.page_source)
    out = shots_dir / "login.png"
    driver.save_screenshot(str(out))
    print("Screenshot saved  :", out)
finally:
    driver.quit()
    print("Session closed")
