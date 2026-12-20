import os
import time
from selenium.webdriver.common.by import By
from lab_config import BASE_URL, login, make_driver, reset_data

reset_data()
driver = make_driver()
driver.implicitly_wait(float(os.getenv("IMPLICIT", "0")))
try:
    login(driver)
    driver.get(f"{BASE_URL}/reports")
    print("Status:", driver.find_element(By.ID, "report-status").text)
    start = time.monotonic()
    driver.find_element(By.ID, "export-btn").click()
    print(f"Found and clicked export button after {time.monotonic() - start:.1f}s")
finally:
    driver.quit()
