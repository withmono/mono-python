from __future__ import annotations

import asyncio

import pytest

from mono import (
    APIStatusError,
    AuthenticationError,
    BadRequestError,
    ConflictError,
    InternalServerError,
    MonoError,
    MonoResponse,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    UnprocessableEntityError,
    ValidationError,
)
from tests.conftest import TEST_KEY, Recorder, make_async_client, make_client


@pytest.mark.parametrize(
    ("status_code", "error_class"),
    [
        (400, BadRequestError),
        (401, AuthenticationError),
        (403, PermissionDeniedError),
        (404, NotFoundError),
        (409, ConflictError),
        (422, UnprocessableEntityError),
        (429, RateLimitError),
        (500, InternalServerError),
        (502, InternalServerError),
        (503, InternalServerError),
        (402, APIStatusError),
        (418, APIStatusError),
        (302, APIStatusError),
    ],
)
def test_status_mapping(status_code: int, error_class: type[APIStatusError]) -> None:
    body = {"status": "failed", "message": "Something specific went wrong", "data": None}
    recorder = Recorder(status_code=status_code, json=body, headers={"x-request-id": "req_1"})
    with pytest.raises(APIStatusError) as info:
        make_client(recorder).request("POST", "/x", body={"a": 1})
    error = info.value
    assert type(error) is error_class
    assert isinstance(error, MonoError)
    assert error.status_code == status_code
    assert error.message == "Something specific went wrong"
    assert str(error) == "Something specific went wrong"
    assert error.body == body
    assert error.headers["x-request-id"] == "req_1"
    assert isinstance(error.response, MonoResponse)
    assert error.response.status_code == status_code
    assert error.response.raw == body
    assert TEST_KEY not in str(error) and TEST_KEY not in repr(error)
    assert len(recorder.requests) == 1


def test_validation_error_grouping() -> None:
    assert issubclass(BadRequestError, ValidationError)
    assert issubclass(UnprocessableEntityError, ValidationError)
    assert issubclass(ValidationError, APIStatusError)
    assert not issubclass(NotFoundError, ValidationError)


def test_generic_message_for_non_json_error_body() -> None:
    recorder = Recorder(status_code=502, content=b"<html>Bad Gateway</html>")
    with pytest.raises(InternalServerError) as info:
        make_client(recorder).request("GET", "/x")
    assert info.value.message == "HTTP 502"
    assert info.value.body == "<html>Bad Gateway</html>"
    assert info.value.response.raw is None
    assert info.value.response.content == b"<html>Bad Gateway</html>"


@pytest.mark.parametrize("body", [{"error": "nope"}, {"message": None}, {"message": ""}, ["x"]])
def test_generic_message_when_message_field_unusable(body: object) -> None:
    with pytest.raises(NotFoundError) as info:
        make_client(Recorder(status_code=404, json=body)).request("GET", "/x")
    assert info.value.message == "HTTP 404"
    assert info.value.body == body


def test_secret_key_redacted_if_echoed_by_server() -> None:
    recorder = Recorder(status_code=401, json={"message": f"Invalid key {TEST_KEY}"})
    with pytest.raises(AuthenticationError) as info:
        make_client(recorder).request("GET", "/x")
    assert TEST_KEY not in str(info.value) and TEST_KEY not in repr(info.value)


def test_async_error_mapping() -> None:
    recorder = Recorder(status_code=404, json={"message": "Account not found"})
    with pytest.raises(NotFoundError) as info:
        asyncio.run(make_async_client(recorder).request("GET", "/v2/accounts/x"))
    assert info.value.message == "Account not found"
    assert info.value.status_code == 404
