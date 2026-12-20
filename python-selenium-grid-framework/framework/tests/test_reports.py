from pages.reports_page import ReportsPage

def test_report_rows(logged_in, driver, base_url):
    page = ReportsPage(driver, base_url).open().wait_until_ready()
    assert page.rows() == ["Hardware: 10", "Network: 3", "Software: 25"]

def test_export_alert(logged_in, driver, base_url):
    page = ReportsPage(driver, base_url).open().wait_until_ready()
    assert page.export() == "Export queued: 38 units"
