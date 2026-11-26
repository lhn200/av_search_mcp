"""
av_search_mcp - MCP server for searching movies by actor/actress name.

Powered by TMDB (The Movie Database) API.
Requires environment variable TMDB_API_KEY (v3 API key or v4 read access token).

Run:
    python server.py
"""

import os
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w500"

mcp = FastMCP("av-search")


def _get_api_key() -> str:
    key = os.environ.get("TMDB_API_KEY", "").strip()
    if not key:
        raise ValueError(
            "TMDB_API_KEY is not set. Get a free API key at "
            "https://www.themoviedb.org/settings/api and set the "
            "TMDB_API_KEY environment variable."
        )
    return key


async def _tmdb_get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Perform an authenticated GET request against the TMDB API."""
    key = _get_api_key()
    params = dict(params or {})
    headers = {"Accept": "application/json"}
    # v4 read access tokens are JWTs (start with "eyJ"), v3 keys are short hex strings.
    if key.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {key}"
    else:
        params["api_key"] = key

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(f"{TMDB_BASE_URL}{path}", params=params, headers=headers)
        if resp.status_code == 401:
            raise ValueError("TMDB rejected the API key (401). Check TMDB_API_KEY.")
        resp.raise_for_status()
        return resp.json()


def _poster_url(path: str | None) -> str | None:
    return f"{TMDB_IMAGE_BASE}{path}" if path else None


def _brief_movie(movie: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": movie.get("id"),
        "title": movie.get("title"),
        "original_title": movie.get("original_title"),
        "release_date": movie.get("release_date"),
        "character": movie.get("character"),
        "vote_average": movie.get("vote_average"),
        "popularity": movie.get("popularity"),
        "overview": movie.get("overview"),
        "poster": _poster_url(movie.get("poster_path")),
        "tmdb_url": f"https://www.themoviedb.org/movie/{movie.get('id')}",
    }


@mcp.tool()
async def search_movies_by_actor(
    actor_name: str,
    limit: int = 10,
    language: str = "zh-CN",
) -> dict[str, Any]:
    """Search movies by an actor/actress name (supports Chinese or English names).

    Finds the best-matching person on TMDB and returns their movie credits,
    sorted by release date (newest first).

    Args:
        actor_name: Actor/actress name, e.g. "周星驰" or "Tom Hanks".
        limit: Maximum number of movies to return (1-50, default 10).
        language: TMDB language tag for titles/overviews (default "zh-CN").
    """
    limit = max(1, min(limit, 50))
    try:
        search = await _tmdb_get(
            "/search/person",
            {"query": actor_name, "language": language, "include_adult": "false"},
        )
        results = search.get("results", [])
        if not results:
            return {"actor": actor_name, "movies": [], "message": f"No person found for '{actor_name}'."}

        person = results[0]  # most popular match
        credits = await _tmdb_get(
            f"/person/{person['id']}/movie_credits", {"language": language}
        )
        cast = credits.get("cast", [])
        # Deduplicate by movie id, keep the first (most prominent) credit.
        seen: set[int] = set()
        movies: list[dict[str, Any]] = []
        for m in cast:
            mid = m.get("id")
            if mid in seen:
                continue
            seen.add(mid)
            movies.append(m)
        movies.sort(key=lambda m: m.get("release_date") or "", reverse=True)

        return {
            "actor": {
                "id": person.get("id"),
                "name": person.get("name"),
                "original_name": person.get("original_name"),
                "known_for_department": person.get("known_for_department"),
                "profile_picture": _poster_url(person.get("profile_path")),
                "tmdb_url": f"https://www.themoviedb.org/person/{person.get('id')}",
            },
            "total_movies": len(movies),
            "movies": [_brief_movie(m) for m in movies[:limit]],
            "other_candidates": [
                {"id": p.get("id"), "name": p.get("name")} for p in results[1:4]
            ],
        }
    except (ValueError, httpx.HTTPError) as e:
        return {"error": str(e)}


@mcp.tool()
async def search_actor(actor_name: str, language: str = "zh-CN") -> dict[str, Any]:
    """Search actors/actresses by name and return candidate persons with their IDs.

    Useful when a name is ambiguous and you want to pick the right person
    before calling get_actor_movies.

    Args:
        actor_name: Actor/actress name, e.g. "梁朝伟" or "Scarlett Johansson".
        language: TMDB language tag (default "zh-CN").
    """
    try:
        search = await _tmdb_get(
            "/search/person",
            {"query": actor_name, "language": language, "include_adult": "false"},
        )
        persons = [
            {
                "id": p.get("id"),
                "name": p.get("name"),
                "original_name": p.get("original_name"),
                "known_for_department": p.get("known_for_department"),
                "popularity": p.get("popularity"),
                "known_for": [
                    m.get("title") or m.get("name") for m in p.get("known_for", [])
                ],
                "profile_picture": _poster_url(p.get("profile_path")),
            }
            for p in search.get("results", [])[:10]
        ]
        return {"query": actor_name, "persons": persons}
    except (ValueError, httpx.HTTPError) as e:
        return {"error": str(e)}


@mcp.tool()
async def get_actor_movies(
    person_id: int,
    limit: int = 20,
    language: str = "zh-CN",
) -> dict[str, Any]:
    """List movies of a specific TMDB person ID (sorted by release date, newest first).

    Args:
        person_id: TMDB person ID (from search_actor or search_movies_by_actor).
        limit: Maximum number of movies to return (1-50, default 20).
        language: TMDB language tag (default "zh-CN").
    """
    limit = max(1, min(limit, 50))
    try:
        credits = await _tmdb_get(f"/person/{person_id}/movie_credits", {"language": language})
        cast = credits.get("cast", [])
        seen: set[int] = set()
        movies: list[dict[str, Any]] = []
        for m in cast:
            mid = m.get("id")
            if mid in seen:
                continue
            seen.add(mid)
            movies.append(m)
        movies.sort(key=lambda m: m.get("release_date") or "", reverse=True)
        return {
            "person_id": person_id,
            "total_movies": len(movies),
            "movies": [_brief_movie(m) for m in movies[:limit]],
        }
    except (ValueError, httpx.HTTPError) as e:
        return {"error": str(e)}


@mcp.tool()
async def get_movie_details(movie_id: int, language: str = "zh-CN") -> dict[str, Any]:
    """Get detailed information about a movie by TMDB movie ID.

    Args:
        movie_id: TMDB movie ID (from search_movies_by_actor results).
        language: TMDB language tag (default "zh-CN").
    """
    try:
        m = await _tmdb_get(f"/movie/{movie_id}", {"language": language})
        return {
            "id": m.get("id"),
            "title": m.get("title"),
            "original_title": m.get("original_title"),
            "tagline": m.get("tagline"),
            "release_date": m.get("release_date"),
            "runtime_minutes": m.get("runtime"),
            "genres": [g.get("name") for g in m.get("genres", [])],
            "vote_average": m.get("vote_average"),
            "vote_count": m.get("vote_count"),
            "overview": m.get("overview"),
            "poster": _poster_url(m.get("poster_path")),
            "homepage": m.get("homepage"),
            "imdb_url": (
                f"https://www.imdb.com/title/{m['imdb_id']}" if m.get("imdb_id") else None
            ),
            "tmdb_url": f"https://www.themoviedb.org/movie/{movie_id}",
        }
    except (ValueError, httpx.HTTPError) as e:
        return {"error": str(e)}


if __name__ == "__main__":
    mcp.run(transport="stdio")