from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from pages.base_page import BasePage

class AddItemPage(BasePage):
    PATH = "/add"
    NAME = (By.ID, "name")
    CATEGORY = (By.ID, "category")
    QTY = (By.ID, "qty")
    CRITICAL = (By.ID, "critical")
    SAVE = (By.ID, "save-btn")

    def fill(self, name, category, qty=1, critical=False):
        if name:
            self.type_into(self.NAME, name)
        if category:
            Select(self.find(self.CATEGORY)).select_by_visible_text(category)
        self.type_into(self.QTY, str(qty))
        box = self.find(self.CRITICAL)
        if box.is_selected() != critical:
            box.click()
        return self

    def save(self):
        self.click(self.SAVE)
        return self
