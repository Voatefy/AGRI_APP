import httpx
import pytest
from pydantic import SecretStr

from app.services.agronomy import isdasoil_service
from app.services.agronomy.isdasoil_service import (
    IsdaSoilAuthenticationError,
    IsdaSoilError,
    IsdaSoilService,
)


HTTPX_CLIENT = httpx.Client


def make_service(monkeypatch, handler):
    monkeypatch.setattr(isdasoil_service.settings, "ISDA_BASE_URL", "https://isda.test")
    monkeypatch.setattr(isdasoil_service.settings, "ISDA_USERNAME", "test-user")
    monkeypatch.setattr(
        isdasoil_service.settings,
        "ISDA_PASSWORD",
        SecretStr("test-password"),
    )
    monkeypatch.setattr(
        isdasoil_service.httpx,
        "Client",
        lambda timeout: HTTPX_CLIENT(
            transport=httpx.MockTransport(handler),
            timeout=timeout,
        ),
    )
    return IsdaSoilService()


def login_response(request, payload=None, status_code=200):
    return httpx.Response(
        status_code,
        json=(
            {"access_token": "jwt-token", "expires_in": 3600}
            if payload is None
            else payload
        ),
        request=request,
    )


def test_authentication_caches_jwt_and_requests_properties(monkeypatch):
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path == "/login":
            return login_response(request)
        return httpx.Response(
            200,
            json={"property": {"ph": []}},
            request=request,
        )

    service = make_service(monkeypatch, handler)

    result = service.get_soil_properties(-18.9, 47.5, depth="0-20")
    service._authenticate()

    assert result == {"depth": "0-20", "properties": {"ph": []}}
    assert [request.method for request in requests] == ["POST", "GET"]
    assert requests[0].url.path == "/login"
    assert b"username=test-user" in requests[0].content
    assert b"password=test-password" in requests[0].content
    assert requests[1].headers["Authorization"] == "Bearer jwt-token"
    assert dict(requests[1].url.params) == {
        "lat": "-18.9",
        "lon": "47.5",
        "depth": "0-20",
    }

    service.close()


def test_unauthorized_request_refreshes_jwt_and_retries_once(monkeypatch):
    login_count = 0
    property_tokens = []

    def handler(request):
        nonlocal login_count
        if request.url.path == "/login":
            login_count += 1
            return login_response(
                request,
                {"access_token": f"jwt-{login_count}", "expires_in": 3600},
            )

        property_tokens.append(request.headers["Authorization"])
        if len(property_tokens) == 1:
            return httpx.Response(401, request=request)
        return httpx.Response(200, json={"property": {}}, request=request)

    service = make_service(monkeypatch, handler)

    assert service.get_soil_properties(-18.9, 47.5)["properties"] == {}
    assert login_count == 2
    assert property_tokens == ["Bearer jwt-1", "Bearer jwt-2"]

    service.close()


def test_second_unauthorized_response_raises_authentication_error(monkeypatch):
    def handler(request):
        if request.url.path == "/login":
            return login_response(request)
        return httpx.Response(401, request=request)

    service = make_service(monkeypatch, handler)

    with pytest.raises(IsdaSoilAuthenticationError, match="renouvellement"):
        service.get_soil_properties(-18.9, 47.5)

    service.close()


def test_authentication_http_error_is_classified(monkeypatch):
    def handler(request):
        return httpx.Response(503, request=request)

    service = make_service(monkeypatch, handler)

    with pytest.raises(IsdaSoilAuthenticationError, match="authentification"):
        service.get_soil_properties(-18.9, 47.5)

    service.close()


def test_soil_http_error_is_classified(monkeypatch):
    def handler(request):
        if request.url.path == "/login":
            return login_response(request)
        return httpx.Response(503, request=request)

    service = make_service(monkeypatch, handler)

    with pytest.raises(IsdaSoilError, match="503"):
        service.get_soil_properties(-18.9, 47.5)

    service.close()


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {},
        {"access_token": ""},
        {"access_token": "jwt", "expires_in": "not-a-number"},
        {"access_token": "jwt", "expires_in": "NaN"},
        {"access_token": "jwt", "expires_in": "Infinity"},
        {"access_token": "jwt", "expires_in": 10**400},
        {"access_token": "jwt", "expires_in": 0},
        {"access_token": "jwt", "expires_in": -1},
    ],
)
def test_invalid_authentication_payload_is_rejected(monkeypatch, payload):
    def handler(request):
        return login_response(request, payload)

    service = make_service(monkeypatch, handler)

    with pytest.raises(IsdaSoilAuthenticationError):
        service.get_soil_properties(-18.9, 47.5)

    service.close()


def test_invalid_authentication_json_is_rejected(monkeypatch):
    def handler(request):
        return httpx.Response(200, content=b"not-json", request=request)

    service = make_service(monkeypatch, handler)

    with pytest.raises(IsdaSoilAuthenticationError, match="JSON"):
        service.get_soil_properties(-18.9, 47.5)

    service.close()


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {},
        {"property": []},
    ],
)
def test_invalid_soil_response_structure_is_rejected(monkeypatch, payload):
    def handler(request):
        if request.url.path == "/login":
            return login_response(request)
        return httpx.Response(200, json=payload, request=request)

    service = make_service(monkeypatch, handler)

    with pytest.raises(IsdaSoilError, match="Structure inattendue"):
        service.get_soil_properties(-18.9, 47.5)

    service.close()


def test_invalid_soil_json_is_rejected(monkeypatch):
    def handler(request):
        if request.url.path == "/login":
            return login_response(request)
        return httpx.Response(200, content=b"not-json", request=request)

    service = make_service(monkeypatch, handler)

    with pytest.raises(IsdaSoilError, match="JSON invalide"):
        service.get_soil_properties(-18.9, 47.5)

    service.close()


def test_context_manager_closes_http_client(monkeypatch):
    def handler(request):
        if request.url.path == "/login":
            return login_response(request)
        return httpx.Response(200, json={"property": {}}, request=request)

    with make_service(monkeypatch, handler) as service:
        assert service.client.is_closed is False

    assert service.client.is_closed is True
