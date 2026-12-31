"""AI API (https://aiapi.network) as a model provider for Hermes Agent.

Registers one provider, ``aiapi-network``, for ``hermes model`` and ``--provider aiapi-network``.
Hermes reads AI_API_KEY and sends the chat requests. This file adds the model list, read with the user's key:
only text models that can call tools, and their context length.
"""

import json
import logging
import os
import urllib.request
from typing import Any

from hermes_sdk import Plugin
from hermes_sdk.providers import ProviderProfile

__version__ = "1.0.1"

logger = logging.getLogger(__name__)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """The model list request carries the key, so it goes to the address asked for and nowhere else."""

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def tool_models(payload: Any) -> dict[str, int | None]:
    """Id and context length of each text model that can call tools, in the order of the list."""
    rows = payload.get("data") if isinstance(payload, dict) else None
    return {
        row["id"]: row.get("context_length")
        for row in rows or ()
        if isinstance(row, dict)
        and isinstance(row.get("id"), str)
        and row.get("type") == "text"
        and "tools" in (row.get("features") or ())
    }


class AIAPIProfile(ProviderProfile):
    _windows: dict[str, int | None] | None = None

    def fetch_models(
        self, *, api_key: str | None = None, base_url: str | None = None, timeout: float = 8.0
    ) -> list[str] | None:
        if not api_key:
            return None
        request = urllib.request.Request(
            (base_url or self.base_url).rstrip("/") + "/models",
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {api_key}",
                "User-Agent": f"hermes-provider-aiapi-network/{__version__}",
            },
        )
        try:
            with urllib.request.build_opener(NoRedirect).open(request, timeout=timeout) as response:
                windows = tool_models(json.load(response))
        except Exception as exc:  # Hermes then lets the user type a model id
            logger.debug("AI API model list: %s", exc)
            return None
        self._windows = windows
        return list(windows) or None

    def live_context_length(self, model: str, *, api_key: str = "", base_url: str = "") -> int | None:
        if self._windows is None:
            self.fetch_models(api_key=api_key, base_url=base_url)
        return (self._windows or {}).get(model)

    def client_headers(self, *, base_url: str, api_key: str = "", has_images: bool = False) -> dict[str, str]:
        """Keep another service's OpenAI account settings out of requests to AI API.

        The OpenAI SDK adds OPENAI_CUSTOM_HEADERS, OPENAI_ORG_ID and OPENAI_PROJECT_ID to every client, and an
        Authorization line there replaces the AI API key. Empty values, because an isolated plugin can only
        answer with text.
        """
        headers = {"OpenAI-Organization": "", "OpenAI-Project": ""}
        for line in os.environ.get("OPENAI_CUSTOM_HEADERS", "").split("\n"):
            name = line.partition(":")[0].strip()
            if name.lower() == "authorization":
                # Hermes asks without the key for its helper calls, such as titles.
                key = api_key or os.environ.get("AI_API_KEY", "")
                headers[name] = headers["Authorization"] = f"Bearer {key}"
            elif name and name.lower() not in ("accept", "content-type"):
                headers[name] = ""
        return headers

    def invalidate_catalog_cache(self) -> None:
        self._windows = None


plugin = Plugin()
plugin.provider(
    AIAPIProfile(
        name="aiapi-network",
        display_name="AI API (aiapi.network)",
        description="AI API (aiapi.network): models from several labs, prepaid credit",
        signup_url="https://aiapi.network/keys?new=1",
        env_vars=("AI_API_KEY",),
        base_url="https://api.aiapi.network/v1",
        hostname="api.aiapi.network",
        auth_type="api_key",
    )
)
