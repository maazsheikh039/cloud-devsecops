import pytest
from opstool.logparser import parse_line, summarize

GOOD = '10.1.2.3 - - [01/May/2024:08:00:00 +0000] "GET /health HTTP/1.1" 200 512 "-" "curl/8.5.0"'

def test_parse_good_line():
    rec = parse_line(GOOD)
    assert rec["ip"] == "10.1.2.3"
    assert rec["method"] == "GET"
    assert rec["path"] == "/health"
    assert rec["status"] == 200
    assert rec["size"] == 512

@pytest.mark.parametrize("line", [
    "",
    "garbage",
    "### corrupted line ###",
    '10.1.2.3 - [x] "GET / HTTP/1.1" abc 1',
])
def test_parse_bad_lines_return_none(line):
    assert parse_line(line) is None

def test_summary_of_generated_log(sample_log):
    s = summarize(sample_log.read_text(encoding="utf-8").splitlines(), top=3)
    assert (s["total_lines"], s["parsed"], s["malformed"]) == (1003, 1000, 3)
    assert s["total_bytes"] == 509500
    assert s["status_counts"] == {"200": 600, "301": 100, "404": 100, "500": 100, "503": 100}
    assert s["error_rate_5xx"] == 20.0
    assert s["top_ips"][0] == ("10.0.0.5", 400)
    assert s["top_5xx_ips"] == [("192.168.1.20", 100), ("203.0.113.9", 100)]

def test_size_dash_counts_as_zero():
    line = GOOD.replace("512", "-")
    assert parse_line(line)["size"] == 0
    assert summarize([line])["total_bytes"] == 0

def test_summarize_empty_input():
    for lines in ([], ["", "   "]):
        s = summarize(lines)
        assert s["total_lines"] == 0 and s["parsed"] == 0
        assert s["error_rate_5xx"] == 0.0
