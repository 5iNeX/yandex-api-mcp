"""Public service boundaries. No test contacts a real provider."""

import json
from unittest.mock import Mock

import pytest
import requests

from mcp_yandex_ad import server
from mcp_yandex_ad.accounts_store import read_accounts_file, upsert_account
from mcp_yandex_ad.audience_client import AudienceError, audience_access_info
from mcp_yandex_ad.config import load_config
from mcp_yandex_ad.oauth import request_tokens
from mcp_yandex_ad.retry import is_transient_error, with_retries
from mcp_yandex_ad.wordstat_client import WordstatClient, WordstatError


@pytest.mark.parametrize("edition", [None, "typo", "public"])
def test_source_defaults_to_public(monkeypatch, edition):
    monkeypatch.setattr("mcp_yandex_ad.config._read_edition_marker", lambda: None)
    if edition is None:
        monkeypatch.delenv("MCP_EDITION", raising=False)
    else:
        monkeypatch.setenv("MCP_EDITION", edition)
    monkeypatch.setenv("MCP_PUBLIC_READONLY", "false")
    monkeypatch.setenv("MCP_WRITE_ENABLED", "true")
    monkeypatch.setenv("MCP_AUTH_TOOLS_ENABLED", "true")
    config = load_config()
    assert config.public_readonly and not config.write_enabled and not config.auth_tools_enabled
    assert "direct.raw_call" not in {tool.name for tool in server.tool_definitions(config)}


def test_project_registry_is_read_only_and_exposes_only_bindings(tmp_path):
    path = tmp_path / "profiles.json"
    original = json.dumps({"projects": [{
        "id": "sample", "direct": {"client_login": "demo"}, "default_counter": 123,
        "token": "fixture-only", "webmaster_hosts": ["example.org"],
    }]})
    path.write_text(original)
    assert read_accounts_file(str(path))["accounts"] == [{
        "id": "sample", "direct_client_login": "demo", "metrica_counter_ids": ["123"],
    }]
    with pytest.raises(ValueError, match="read-only"):
        upsert_account(str(path), account_id="second", patch={})
    assert path.read_text() == original


def test_audience_404_fallback_discloses_no_segment_data():
    error = AudienceError("missing", response=Mock(status_code=404))
    call = Mock(side_effect=[error, {"segments": [{"id": 123}]}])
    data = audience_access_info(call)
    assert data["available"] and data["user_info"] is None and "segments" not in data
    call.assert_called_with("GET", "/segments", params={"limit": 1})


def test_audience_denied_access_is_not_hidden():
    call = Mock(side_effect=AudienceError("denied", response=Mock(status_code=403)))
    with pytest.raises(AudienceError):
        audience_access_info(call)
    assert call.call_count == 1


def test_mcp_error_flag_and_log_privacy(caplog):
    error = server._error_response("search_serp", ValueError("private query"))
    assert error.isError
    assert error.structuredContent == json.loads(error.content[0].text)
    assert "private query" not in caplog.text


def test_oauth_redirect_rejected(monkeypatch):
    post = Mock(return_value=Mock(status_code=307))
    monkeypatch.setattr(requests, "post", post)
    with pytest.raises(requests.HTTPError):
        request_tokens({"code": "fixture"}, 10)
    assert post.call_args.kwargs["allow_redirects"] is False
    post.return_value.json.assert_not_called()


@pytest.mark.parametrize("cause,retry", [(requests.Timeout(), True), (requests.exceptions.SSLError(), False)])
def test_wordstat_transport_errors_and_billing_scope(monkeypatch, cause, retry):
    post = Mock(side_effect=cause)
    monkeypatch.setattr(requests, "post", post)
    client = WordstatClient("configured", api_key="fixture")
    with pytest.raises(WordstatError) as err:
        client.post("topRequests", {"folderId": "untrusted"})
    assert is_transient_error(err.value) is retry
    assert post.call_args.kwargs["json"]["folderId"] == "configured"
    assert post.call_args.kwargs["allow_redirects"] is False


def test_retry_delay_respects_provider_minimum():
    error = WordstatError("quota", response=Mock(status_code=429, headers={"Retry-After": "4"}))
    pauses = []
    call = Mock(side_effect=[error, "ok"])
    assert with_retries(call, max_attempts=2, base_delay_seconds=1,
                        max_delay_seconds=5, sleep=pauses.append) == "ok"
    assert pauses == [4]
    call = Mock(side_effect=error)
    with pytest.raises(WordstatError):
        with_retries(call, max_attempts=2, base_delay_seconds=1,
                     max_delay_seconds=3, sleep=pauses.append)
    assert call.call_count == 1


def test_dashboard_inline_data_round_trip():
    original = {"label": "</script> & Сводка"}
    rendered = server._dashboard_render_html("/*__DATA_JSON__*/", data_json=json.dumps(original))
    assert "<" not in rendered and json.loads(rendered) == original


def test_dashboard_output_boundary(monkeypatch, tmp_path):
    root = tmp_path / "dashboards"
    root.mkdir()
    monkeypatch.setenv("MCP_DASHBOARD_ROOT", str(root))
    (root / "alias").symlink_to(tmp_path, target_is_directory=True)
    for invalid in ("../escape", str(tmp_path), "alias/escape"):
        with pytest.raises(ValueError, match="MCP_DASHBOARD_ROOT"):
            server._dashboard_directory(invalid)
    assert server._dashboard_directory("reports") == root / "reports"
    target = tmp_path / "other.json"
    target.write_text("unchanged")
    output = root / "report.json"
    output.symlink_to(target)
    server._write_dashboard_file(output, "report")
    assert target.read_text() == "unchanged"
    assert output.read_text() == "report"


def test_utm_join_requires_tracking_evidence():
    from mcp_yandex_ad.hf_join import HFError, handle
    with pytest.raises(HFError, match="actual utm_campaign"):
        handle("join.hf.direct_vs_metrica_by_utm", Mock(config=Mock(hf_enabled=True)), {
            "campaign_id": 123, "campaign_name": "Renamed", "counter_id": "42",
            "date_from": "2026-01-01", "date_to": "2026-01-02",
        })
