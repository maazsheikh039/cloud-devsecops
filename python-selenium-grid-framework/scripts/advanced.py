from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from lab_config import BASE_URL, login, make_driver, reset_data

reset_data()
driver = make_driver()
wait = WebDriverWait(driver, 10)
try:
    login(driver)

    # 1. Confirm dialog: dismiss
    row_xpath = "//tr[@data-sku='SW-001']"
    driver.find_element(By.XPATH, row_xpath + "//button[contains(@class, 'delete-btn')]").click()
    alert = wait.until(EC.alert_is_present())
    print(f"Confirm text: {alert.text}")
    alert.dismiss()
    print(f"After dismiss, SW-001 rows: {len(driver.find_elements(By.XPATH, row_xpath))}")

    # 2. Confirm dialog: accept, and observe a stale element
    row = driver.find_element(By.XPATH, row_xpath)
    row.find_element(By.CSS_SELECTOR, "button.delete-btn").click()
    wait.until(EC.alert_is_present()).accept()
    wait.until(EC.staleness_of(row))
    flash = wait.until(EC.visibility_of_element_located((By.ID, "flash")))
    print(f"Flash: {flash.text}")
    try:
        _ = row.text
        print("Old row reference still valid (unexpected)")
    except StaleElementReferenceException:
        print("Old row reference is stale (page was reloaded)")

    # 3. JavaScript execution
    count = driver.execute_script(
        "return document.querySelectorAll('#inventory-table tbody tr').length;"
    )
    print(f"Rows via JavaScript: {count}")

    # 4. iframe
    driver.get(f"{BASE_URL}/reports")
    wait.until(EC.frame_to_be_available_and_switch_to_it((By.ID, "status-frame")))
    print(f"Inside iframe: {driver.find_element(By.ID, 'widget-status').text}")
    driver.switch_to.default_content()
    print(f"Back in main page, heading: {driver.find_element(By.TAG_NAME, 'h1').text}")

    # 5. Multiple windows
    main = driver.current_window_handle
    driver.find_element(By.ID, "popout-link").click()
    wait.until(EC.number_of_windows_to_be(2))
    new = [h for h in driver.window_handles if h != main][0]
    driver.switch_to.window(new)
    wait.until(EC.title_is("Status Widget"))
    print(f"New window title: {driver.title}")
    driver.close()
    driver.switch_to.window(main)
    print(f"Windows open: {len(driver.window_handles)}, current title: {driver.title}")

    # 6. Cookies
    cookie = driver.get_cookie("session")
    http_only = cookie.get("httpOnly") if cookie else None
    print(f"Session cookie present: {cookie is not None}, httpOnly: {http_only}")
    driver.delete_all_cookies()
    driver.get(f"{BASE_URL}/inventory")
    print(f"After deleting cookies, title: {driver.title}")
finally:
    driver.quit()
