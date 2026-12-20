from selenium.webdriver.common.by import By
from lab_config import BASE_URL, login, make_driver, reset_data

reset_data()
driver = make_driver()
try:
    login(driver)

    # 1. By.ID: read the text of the element with id "current-user"
    user = driver.find_element(By.ID, "current-user").text
    print(f"Logged in as: {user}")

    # 2. By.CSS_SELECTOR: find ALL body rows of the table
    rows = driver.find_elements(By.CSS_SELECTOR, "#inventory-table tbody tr")
    print(f"Rows found: {len(rows)}")

    total = 0
    for row in rows:
        # 3. Read the row's data-sku attribute with get_attribute()
        sku = row.get_attribute("data-sku")
        # 4. By.TAG_NAME: collect the text of the first 5 <td> cells of this row
        cells = [td.text for td in row.find_elements(By.TAG_NAME, "td")[:5]]
        assert sku == cells[0], "data-sku attribute must match the first cell"
        total += int(cells[3])
        print(" | ".join(cells))

    # 5. By.XPATH: find table rows whose class contains 'critical'
    critical = driver.find_elements(
        By.XPATH,
        "//table[@id='inventory-table']//tr[contains(@class, 'critical')]",
    )
    print(f"Critical items: {len(critical)}")
    print(f"Total units: {total}")

    # 6. By.CSS_SELECTOR: list the text of every <a> inside #main-nav
    nav = [a.text for a in driver.find_elements(By.CSS_SELECTOR, "#main-nav a")]
    print(f"Nav links: {nav}")

    # 7. By.LINK_TEXT: get the absolute href of the "Add item" link
    add_href = driver.find_element(By.LINK_TEXT, "Add item").get_attribute("href")
    print(f"Add item href: {add_href}")

    # 8. By.PARTIAL_LINK_TEXT: find the link containing "Log" and print its text
    partial = driver.find_element(By.PARTIAL_LINK_TEXT, "Log").text
    print(f"Partial link match: {partial}")

    # 9. By.NAME: open /add and read the "value" attribute of the field named qty
    driver.get(f"{BASE_URL}/add")
    default_qty = driver.find_element(By.NAME, "qty").get_attribute("value")
    print(f"Default qty (By.NAME): {default_qty}")
finally:
    driver.quit()
