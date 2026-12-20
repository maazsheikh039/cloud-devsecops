import pytest
from pages.login_page import LoginPage

@pytest.mark.smoke
def test_valid_login(driver, base_url):
    inventory = LoginPage(driver, base_url).open().login_expect_success("admin", "s3cret")
    assert inventory.title == "Inventory - OpsInventory"
    assert inventory.flash_text() == "Welcome, admin"

@pytest.mark.parametrize("username,password", [
    ("admin", "wrong"),
    ("nobody", "s3cret"),
    ("", ""),
])
def test_invalid_login(driver, base_url, username, password):
    page = LoginPage(driver, base_url).open().login(username, password)
    assert page.flash_text() == "Invalid username or password"
    assert driver.current_url.endswith("/login")
