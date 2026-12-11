"""Where research on a topic is actually published, from OpenAlex records."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from app.ai.tools.base import BaseTool
from app.ai.tools.contracts import ToolRequest, ToolResponse

API = "https://api.openalex.org"
# the conference and journal agents ask about the same topic moments apart
_CACHE: dict[str, dict[str, Any]] = {}
_WAITS = (3.0, 10.0)


async def _get(client: httpx.AsyncClient, url: str, params: dict[str, Any]) -> httpx.Response:
    """GET, waiting and retrying when the service asks us to slow down."""
    for wait in _WAITS:
        response = await client.get(url, params=params)
        if response.status_code != 429:
            break
        await asyncio.sleep(wait)
    else:
        response = await client.get(url, params=params)
    response.raise_for_status()
    return response


async def _from_crossref(query: str) -> list[dict[str, Any]]:
    """Count the venues of the records CrossRef ranks closest to the topic."""
    venues: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=30.0) as client:
        for record_type, kind in (("journal-article", "journal"), ("proceedings-article", "conference")):
            response = await _get(
                client,
                "https://api.crossref.org/works",
                {
                    "query.bibliographic": query,
                    "filter": f"type:{record_type},from-pub-date:2018-01-01",
                    "rows": 100,
                    "select": "container-title,publisher",
                },
            )
            found: dict[str, dict[str, Any]] = {}
            for item in response.json()["message"]["items"]:
                name = next(iter(item.get("container-title") or []), "")
                if not name:
                    continue
                entry = found.setdefault(
                    name,
                    {"name": name, "type": kind, "related_works": 0, "publisher": item.get("publisher")},
                )
                entry["related_works"] += 1
            venues += sorted(found.values(), key=lambda v: v["related_works"], reverse=True)[:10]
    return venues


class VenueSearchTool(BaseTool):
    name = "venue_search"
    description = "List journals and conferences that published work on a topic."

    async def execute(self, request: ToolRequest) -> ToolResponse:
        query = str(request.input.get("query", "")).strip()
        if not query:
            return ToolResponse(tool_name=self.name, success=False, error="query is required")
        if query in _CACHE:
            return ToolResponse(tool_name=self.name, success=True, result=_CACHE[query])
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                grouped = await _get(
                    client,
                    f"{API}/works",
                    {
                        "search": query,
                        "filter": "from_publication_date:2018-01-01",
                        "group_by": "primary_location.source.id",
                    },
                )
                counts = {
                    str(g["key"]).rsplit("/", 1)[-1]: int(g["count"])
                    for g in grouped.json().get("group_by", [])
                    if str(g.get("key", "")).rsplit("/", 1)[-1].startswith("S")
                }
                ids = sorted(counts, key=counts.get, reverse=True)[:50]
                venues: list[dict[str, Any]] = []
                if ids:
                    sources = await _get(
                        client,
                        f"{API}/sources",
                        {"filter": f"ids.openalex:{'|'.join(ids)}", "per-page": 50},
                    )
                    for item in sources.json().get("results", []):
                        key = str(item.get("id", "")).rsplit("/", 1)[-1]
                        stats = item.get("summary_stats") or {}
                        venues.append(
                            {
                                "name": item.get("display_name"),
                                "type": item.get("type"),
                                "related_works": counts.get(key, 0),
                                "publisher": item.get("host_organization_name"),
                                "open_access": bool(item.get("is_oa")),
                                "citedness": stats.get("2yr_mean_citedness"),
                                "url": item.get("homepage_url") or item.get("id"),
                            }
                        )
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            try:
                venues = await _from_crossref(query)
            except (httpx.HTTPError, ValueError, KeyError) as second:
                return ToolResponse(
                    tool_name=self.name,
                    success=False,
                    error=f"Venue lookup failed: {exc}; {second}",
                )
            _CACHE[query] = {"venues": venues, "source": "CrossRef"}
            return ToolResponse(tool_name=self.name, success=True, result=_CACHE[query])
        venues.sort(key=lambda v: v["related_works"], reverse=True)
        _CACHE[query] = {"venues": venues, "source": "OpenAlex"}
        return ToolResponse(tool_name=self.name, success=True, result=_CACHE[query])
