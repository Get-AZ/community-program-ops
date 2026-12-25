import pytest
from app.submissions import normalize_submission_url


def test_upgrades_http_to_https():
    assert normalize_submission_url("http://github.com/Get-AZ") == "https://github.com/Get-AZ"


def test_prepends_https_when_scheme_missing():
    assert normalize_submission_url("  gist.github.com/Get-AZ/abc123  ") == "https://gist.github.com/Get-AZ/abc123"


def test_preserves_valid_https_url():
    url = "https://github.com/Get-AZ/community-program-ops"
    assert normalize_submission_url(url) == url


@pytest.mark.parametrize("bad_input", ["", "   ", "not-a-url", "ftp://example.com/file"])
def test_rejects_invalid_urls(bad_input):
    with pytest.raises(ValueError):
        normalize_submission_url(bad_input)
