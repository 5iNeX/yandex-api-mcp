import pytest
from requests import Response

from mcp_yandex_ad import clients, tapi_json


@pytest.mark.parametrize("adapter", [
    clients.direct_adapter.YandexDirectClientAdapter,
    clients.metrika_adapter.YandexMetrikaManagementClientAdapter,
])
def test_adapter_uses_standard_codec(adapter, monkeypatch):
    import orjson

    def unexpected(*args, **kwargs):
        pytest.fail("native codec invoked")

    monkeypatch.setattr(orjson, "loads", unexpected)
    monkeypatch.setattr(orjson, "dumps", unexpected)
    data = {"names": ["тест", 123, True]}
    response = Response()
    response._content = adapter.format_data_to_request(None, data)
    assert response.content == tapi_json.dumps(data)
    assert adapter.response_to_native(None, response) == data
