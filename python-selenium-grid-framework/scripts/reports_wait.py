import time
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from lab_config import BASE_URL, login, make_driver, reset_data

STATUS = (By.ID, "report-status")
ROWS = (By.CSS_SELECTOR, "#report-list li.report-row")
EXPORT = (By.ID, "export-btn")

reset_data()
driver = make_driver()
try:
    login(driver)
    driver.get(f"{BASE_URL}/reports")
    print(f"Status before: {driver.find_element(*STATUS).text}")
    start = time.monotonic()

    try:
        WebDriverWait(driver, 1).until(EC.text_to_be_present_in_element(STATUS, "Report ready"))
        print("Short-timeout demo: report was unexpectedly ready")
    except TimeoutException:
        print(f"Short-timeout demo: TimeoutException after {time.monotonic() - start:.1f}s")

    wait = WebDriverWait(driver, 10, poll_frequency=0.25)
    wait.until(EC.text_to_be_present_in_element(STATUS, "Report ready"))
    print(f"Report ready after {time.monotonic() - start:.1f}s")

    rows = wait.until(EC.presence_of_all_elements_located(ROWS))
    print(f"Rows: {[r.text for r in rows]}")

    wait.until(EC.element_to_be_clickable(EXPORT)).click()

    alert = wait.until(EC.alert_is_present())
    print(f"Alert text: {alert.text}")
    alert.accept()
    print(f"Status after alert: {driver.find_element(*STATUS).text}")
finally:
    driver.quit()
