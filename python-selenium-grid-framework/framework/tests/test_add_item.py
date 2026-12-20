from pages.add_item_page import AddItemPage
from pages.inventory_page import InventoryPage

def test_add_valid_item(logged_in, driver, base_url):
    page = AddItemPage(driver, base_url).open()
    page.fill("Spare SSD 1TB", "Hardware", qty=10, critical=True).save()
    assert page.flash_text() == "Item 'Spare SSD 1TB' added as HW-101"
    inventory = InventoryPage(driver, base_url)
    assert "HW-101" in inventory.skus()
    assert inventory.item_count() == 6

def test_add_requires_fields(logged_in, driver, base_url):
    page = AddItemPage(driver, base_url).open().save()
    assert page.flash_text() == "Name and category are required"
    assert driver.current_url.endswith("/add")
