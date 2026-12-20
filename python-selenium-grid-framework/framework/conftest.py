import os
import pytest
import requests
from selenium import webdriver
from pages.login_page import LoginPage

GRID_URL = os.getenv("GRID_URL", "http://localhost:4444")
BASE_URL = os.getenv("BASE_URL", "http://app:5000")
API_URL = os.getenv("API_URL", "http://localhost:5000")

@pytest.fixture(scope="session")
def base_url():
    return BASE_URL

@pytest.fixture(autouse=True)
def reset_data():
    r = requests.post(f"{API_URL}/api/reset", timeout=5)
    r.raise_for_status()

@pytest.fixture
def driver():
    opts = webdriver.ChromeOptions()
    opts.add_argument("--window-size=1280,900")
    drv = webdriver.Remote(command_executor=GRID_URL, options=opts)
    drv.set_page_load_timeout(30)
    yield drv
    drv.quit()

@pytest.fixture
def logged_in(driver, base_url):
    return LoginPage(driver, base_url).open().login_expect_success("admin", "s3cret")

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        drv = item.funcargs.get("driver")
        if drv is not None:
            os.makedirs("artifacts", exist_ok=True)
            path = os.path.join("artifacts", f"{item.name}.png")
            drv.save_screenshot(path)
            print(f"\nScreenshot saved to {path}")
