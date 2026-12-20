import pytest

SEED_SKUS = ["HW-001", "HW-002", "SW-001", "NW-001", "HW-003"]

@pytest.mark.smoke
def test_seed_rows(logged_in):
    assert logged_in.skus() == SEED_SKUS
    assert logged_in.item_count() == 5

def test_delete_cancel(logged_in):
    assert logged_in.delete("SW-001", accept=False) == "Delete SW-001?"
    assert "SW-001" in logged_in.skus()

def test_delete_accept(logged_in):
    logged_in.delete("SW-001", accept=True)
    assert logged_in.flash_text() == "Item SW-001 deleted"
    assert "SW-001" not in logged_in.skus()
    assert logged_in.item_count() == 4
