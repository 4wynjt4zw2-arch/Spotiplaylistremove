#!/usr/bin/env python3
"""
remove_rap.py
Remove rap/hip-hop tracks from your Spotify Liked Songs library.

Safe-by-default: requires explicit "DELETE" confirmation before modifying the library.
Compatible with Python 3.11+ (and tested against 3.12).
"""
from __future__ import annotations

import os
import sys
import time
from typing import Any

import spotipy
from spotipy.oauth2 import SpotifyOAuth

RAP_KEYWORDS: tuple[str, ...] = (
    "rap",
    "hip hop",
    "hip-hop",
    "trap",
    "drill",
    "gangsta rap",
    "gangster rap",
    "boom bap",
    "conscious hip hop",
    "underground hip hop",
    "alternative hip hop",
    "cloud rap",
    "east coast hip hop",
    "west coast rap",
    "southern hip hop",
    "melodic rap",
    "uk drill",
    "phonk",
)

LIBRARY_PAGE_SIZE = 50
DELETE_BATCH_SIZE = 50

MAX_RETRIES = 5
INITIAL_BACKOFF_SEC = 1.0

SCOPES = "user-library-read user-library-modify"
REDIRECT_URI = os.getenv(
    "SPOTIFY_REDIRECT_URI",
    "http://127.0.0.1:8888/callback",
)
CACHE_PATH = os.getenv("SPOTIFY_CACHE_PATH", ".spotify_cache")


def _with_retry(fn, *args, **kwargs) -> Any:
    backoff = INITIAL_BACKOFF_SEC

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return fn(*args, **kwargs)

        except spotipy.exceptions.SpotifyException as exc:
            if exc.http_status == 401:
                print(
                    f"\n[error] Authentication failed: {exc}",
                    file=sys.stderr,
                )
                sys.exit(2)

            if exc.http_status == 429:
                retry_after = int(
                    getattr(exc, "headers", {}).get("Retry-After", 0) or 1
                )
                wait = max(retry_after, backoff)
                print(
                    f"\n[rate-limit] Sleeping {wait}s ...",
                    file=sys.stderr,
                )
                time.sleep(wait)
                backoff *= 2
                continue

            if exc.http_status >= 500 or exc.http_status == 408:
                if attempt == MAX_RETRIES:
                    raise

                print(
                    f"\n[transient] {exc.http_status}, retrying in {backoff}s ...",
                    file=sys.stderr,
                )
                time.sleep(backoff)
                backoff *= 2
                continue

            raise

        except (ConnectionError, TimeoutError, OSError) as exc:
            if attempt == MAX_RETRIES:
                raise

            print(
                f"\n[network] {exc}, retrying in {backoff}s ...",
                file=sys.stderr,
            )
            time.sleep(backoff)
            backoff *= 2


def build_spotify_client() -> spotipy.Spotify:
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")

    if not client_id or not client_secret:
        print(
            "[error] SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET must be set.",
            file=sys.stderr,
        )
        sys.exit(2)

    auth_manager = SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=REDIRECT_URI,
        scope=SCOPES,
        cache_path=CACHE_PATH,
        open_browser=True,
    )

    return spotipy.Spotify(auth_manager=auth_manager)


def fetch_all_liked_tracks(sp: spotipy.Spotify) -> list[dict]:
    tracks = []
    offset = 0

    print("Fetching Liked Songs ...")

    while True:
        page = _with_retry(
            sp.current_user_saved_tracks,
            limit=LIBRARY_PAGE_SIZE,
            offset=offset,
        )

        if not page or not page.get("items"):
            break

        tracks.extend(page["items"])

        total = page.get("total", 0)

        sys.stdout.write(
            f"\r  loaded {len(tracks)} / {total}"
        )
        sys.stdout.flush()

        if page.get("next") is None:
            break

        offset += LIBRARY_PAGE_SIZE

    print()
    return tracks


def get_artist_genres(
    sp: spotipy.Spotify,
    artist_id: str,
    cache: dict[str, list[str]],
) -> list[str]:

    if artist_id in cache:
        return cache[artist_id]

    if not artist_id:
        cache[artist_id] = []
        return []

    try:
        artist = _with_retry(sp.artist, artist_id)
        genres = list(artist.get("genres") or [])

    except spotipy.exceptions.SpotifyException:
        genres = []

    cache[artist_id] = genres
    return genres


def is_rap(genres: list[str]) -> bool:
    for genre in genres:
        genre = (genre or "").lower()

        for keyword in RAP_KEYWORDS:
            if keyword in genre:
                return True

    return False


def analyze_tracks(
    sp: spotipy.Spotify,
    tracks: list[dict],
) -> list[dict]:

    genre_cache: dict[str, list[str]] = {}
    rap_tracks = []

    print("Analyzing artist genres ...")

    for i, item in enumerate(tracks, start=1):
        track = item.get("track") or {}

        if not track:
            continue

        all_genres = []
        artist_names = []

        for artist in track.get("artists") or []:
            artist_names.append(
                artist.get("name") or "<unknown artist>"
            )

            artist_id = artist.get("id")

            if not artist_id:
                continue

            all_genres.extend(
                get_artist_genres(
                    sp,
                    artist_id,
                    genre_cache,
                )
            )

        if is_rap(all_genres):
            rap_tracks.append(
                {
                    "name": track.get("name"),
                    "uri": track.get("uri"),
                    "artists": artist_names,
                }
            )

        sys.stdout.write(
            f"\r  analyzed {i} / {len(tracks)}"
        )
        sys.stdout.flush()

    print()
    return rap_tracks


def print_rap_report(rap_tracks: list[dict]) -> None:
    print("\n" + "=" * 70)
    print(f"RAP / HIP-HOP TRACKS FOUND: {len(rap_tracks)}")
    print("=" * 70)

    for i, track in enumerate(rap_tracks, start=1):
        print(
            f"{i:>4}. {track['name']} — "
            f"{', '.join(track['artists'])}"
        )

    print("=" * 70)


def delete_tracks(
    sp: spotipy.Spotify,
    uris: list[str],
) -> int:

    removed = 0

    for i in range(
        0,
        len(uris),
        DELETE_BATCH_SIZE,
    ):
        batch = uris[i : i + DELETE_BATCH_SIZE]

        _with_retry(
            sp.current_user_saved_tracks_delete,
            tracks=batch,
        )

        removed += len(batch)

    return removed


def main() -> int:
    sp = build_spotify_client()

    tracks = fetch_all_liked_tracks(sp)

    if not tracks:
        print("Your Liked Songs library is empty.")
        return 0

    rap_tracks = analyze_tracks(sp, tracks)

    print_rap_report(rap_tracks)

    if not rap_tracks:
        print("Nothing to remove.")
        return 0

    print(
        "\nTo proceed, type DELETE "
        "(all caps) and press Enter:"
    )

    try:
        answer = input("> ").strip()

    except (EOFError, KeyboardInterrupt):
        print("\nAborted.")
        return 1

    if answer != "DELETE":
        print("Aborted. No tracks were removed.")
        return 1

    uris = [
        track["uri"]
        for track in rap_tracks
        if track.get("uri")
    ]

    print(
        f"\nDeleting {len(uris)} track(s) "
        "from Liked Songs ..."
    )

    removed = delete_tracks(sp, uris)

    print(f"Done. Removed {removed} track(s).")

    return 0


if __name__ == "__main__":
    sys.exit(main())
