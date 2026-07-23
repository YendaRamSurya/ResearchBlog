"""Thin singleton around the OpenAI SDK client."""
from __future__ import annotations

from functools import lru_cache

from openai import OpenAI

from .secrets import load_openai_key


@lru_cache(maxsize=1)
def get_client() -> OpenAI:
    return OpenAI(api_key=load_openai_key())
