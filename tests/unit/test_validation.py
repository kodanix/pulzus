import pytest
from pydantic import ValidationError

from pulzus.api import MonitorIn


def test_valid_monitor():
    m = MonitorIn(name="site", url="https://example.org/health", interval_s=10)
    assert m.interval_s == 10


@pytest.mark.parametrize("url", ["ftp://x.org", "example.org", "http://", "javascript:alert(1)"])
def test_rejects_non_http_urls(url):
    with pytest.raises(ValidationError):
        MonitorIn(name="x", url=url)


def test_rejects_too_short_interval():
    with pytest.raises(ValidationError):
        MonitorIn(name="x", url="http://a.b", interval_s=1)
