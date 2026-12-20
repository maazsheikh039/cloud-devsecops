from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from pages.base_page import BasePage

class ReportsPage(BasePage):
    PATH = "/reports"
    STATUS = (By.ID, "report-status")
    ROWS = (By.CSS_SELECTOR, "#report-list li.report-row")
    EXPORT = (By.ID, "export-btn")

    def wait_until_ready(self, timeout=10):
        WebDriverWait(self.driver, timeout).until(
            EC.text_to_be_present_in_element(self.STATUS, "Report ready")
        )
        return self

    def rows(self):
        return [e.text for e in self.driver.find_elements(*self.ROWS)]

    def export(self):
        self.click(self.EXPORT)
        alert = self.wait.until(EC.alert_is_present())
        text = alert.text
        alert.accept()
        return text
