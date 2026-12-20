from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from pages.base_page import BasePage

class InventoryPage(BasePage):
    PATH = "/inventory"
    TABLE = (By.ID, "inventory-table")
    ROWS = (By.CSS_SELECTOR, "#inventory-table tbody tr")
    COUNT = (By.ID, "item-count")

    def skus(self):
        self.find(self.TABLE)
        return [r.get_attribute("data-sku") for r in self.driver.find_elements(*self.ROWS)]

    def item_count(self):
        return int(self.find(self.COUNT).text.split()[0])

    def delete(self, sku, accept=True):
        row = self.find((By.CSS_SELECTOR, f"tr[data-sku='{sku}']"))
        row.find_element(By.CSS_SELECTOR, "button.delete-btn").click()
        alert = self.wait.until(EC.alert_is_present())
        text = alert.text
        if accept:
            alert.accept()
            self.wait.until(EC.staleness_of(row))
        else:
            alert.dismiss()
        return text
