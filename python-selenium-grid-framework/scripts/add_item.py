from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait
from lab_config import BASE_URL, login, make_driver, reset_data

FLASH = (By.ID, "flash")

reset_data()
driver = make_driver()
wait = WebDriverWait(driver, 10)
try:
    login(driver)
    driver.get(f"{BASE_URL}/add")

    qty = driver.find_element(By.ID, "qty")
    print(f"Default qty value: {qty.get_attribute('value')}")

    # 1. Type "Spare SSD 1TB" into the #name field
    driver.find_element(By.ID, "name").send_keys("Spare SSD 1TB")

    # 2. Wrap #category in Select(), print all option texts, choose "Hardware", print selected
    category = Select(driver.find_element(By.ID, "category"))
    print(f"Category options: {[o.text for o in category.options]}")
    category.select_by_visible_text("Hardware")
    print(f"Selected category: {category.first_selected_option.text}")

    # 3. Clear #qty and type 10
    qty.clear()
    qty.send_keys("10")

    # 4. Make sure #critical is checked (only click if not already selected)
    crit = driver.find_element(By.ID, "critical")
    if not crit.is_selected():
        crit.click()
    print(f"Critical checked: {crit.is_selected()}")

    # 5. Click #save-btn, then wait for FLASH to be visible
    driver.find_element(By.ID, "save-btn").click()
    flash = wait.until(EC.visibility_of_element_located(FLASH))
    print(f"Flash: {flash.text}")

    # 6. Check row with data-sku HW-101 exists
    rows = driver.find_elements(By.CSS_SELECTOR, "tr[data-sku='HW-101']")
    print(f"Row present for HW-101: {len(rows) == 1}")
    print(f"Item count text: {driver.find_element(By.ID, 'item-count').text}")

    print("--- negative case ---")
    # 7. Open /add, click Save without filling anything, wait for FLASH
    driver.get(f"{BASE_URL}/add")
    driver.find_element(By.ID, "save-btn").click()
    flash = wait.until(EC.visibility_of_element_located(FLASH))
    print(f"Flash: {flash.text}")
    print(f"Still on: {driver.current_url}")
finally:
    driver.quit()
