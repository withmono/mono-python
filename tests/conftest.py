"""Shared test helpers. No test touches the network: every client is wired to a Recorder."""

from __future__ import annotations

import json as jsonlib
from collections.abc import Mapping
from typing import Any, Optional

import httpx
import pytest

from mono import AsyncMono, Mono

TEST_KEY = "test_sk_key"
DEFAULT_JSON = {"status": "successful", "message": "ok", "data": {}}


class Recorder:
    """An ``httpx.MockTransport`` handler that records requests and returns a canned response.

    With neither ``json`` nor ``content`` given, the response body is ``DEFAULT_JSON``.
    """

    def __init__(
        self,
        status_code: int = 200,
        json: Any = None,
        content: Optional[bytes] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        self.status_code = status_code
        self.json = json
        self.content = content
        self.headers = dict(headers or {})
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.content is not None:
            return httpx.Response(self.status_code, content=self.content, headers=self.headers)
        body = DEFAULT_JSON if self.json is None else self.json
        return httpx.Response(self.status_code, json=body, headers=self.headers)

    @property
    def last(self) -> httpx.Request:
        assert self.requests, "no request was sent"
        return self.requests[-1]

    @property
    def last_json(self) -> Any:
        body = self.last.content
        if not body:
            return None
        try:
            return jsonlib.loads(body)
        except ValueError:
            return None

    @property
    def last_query(self) -> dict[str, str]:
        return dict(self.last.url.params)


def make_client(recorder: Any, **kwargs: Any) -> Mono:
    http_client = httpx.Client(transport=httpx.MockTransport(recorder))
    return Mono(TEST_KEY, http_client=http_client, **kwargs)


def make_async_client(recorder: Any, **kwargs: Any) -> AsyncMono:
    http_client = httpx.AsyncClient(transport=httpx.MockTransport(recorder))
    return AsyncMono(TEST_KEY, http_client=http_client, **kwargs)


@pytest.fixture
def recorder() -> Recorder:
    return Recorder()


@pytest.fixture
def client(recorder: Recorder) -> Mono:
    return make_client(recorder)


@pytest.fixture
def async_client(recorder: Recorder) -> AsyncMono:
    return make_async_client(recorder)
