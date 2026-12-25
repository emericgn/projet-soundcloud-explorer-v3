from __future__ import annotations

import json
import re
from pathlib import Path

from app_core import AppConfig, render_graph_html, run_analysis


def _write_sample_caches(tmp_path: Path) -> tuple[Path, Path]:
    artists = [
        {"id": 1, "username": "SeedOne", "permalink": "seedone", "permalink_url": "https://soundcloud.com/seedone"},
        {"id": 2, "username": "SeedTwo", "permalink": "seedtwo", "permalink_url": "https://soundcloud.com/seedtwo"},
        {"id": 10, "username": "KnownArtist", "permalink": "known", "permalink_url": "https://soundcloud.com/known"},
    ]
    seed_cache = {
        "1": [
            {"id": 10, "username": "KnownArtist", "permalink": "known", "permalink_url": "https://soundcloud.com/known"},
            {"id": 20, "username": "DiscoverA", "permalink": "discovera", "permalink_url": "https://soundcloud.com/discovera"},
            {"id": 21, "username": "DiscoverB", "permalink": "discoverb", "permalink_url": "https://soundcloud.com/discoverb"},
        ],
        "2": [
            {"id": 10, "username": "KnownArtist", "permalink": "known", "permalink_url": "https://soundcloud.com/known"},
            {"id": 20, "username": "DiscoverA", "permalink": "discovera", "permalink_url": "https://soundcloud.com/discovera"},
        ],
    }
    liked_path = tmp_path / "liked_artists.json"
    seed_path = tmp_path / "seed_artist_likes_cache.json"
    liked_path.write_text(json.dumps(artists), encoding="utf-8")
    seed_path.write_text(json.dumps(seed_cache), encoding="utf-8")
    return liked_path, seed_path


def _extract_vis_dataset(html: str, name: str) -> list[dict]:
    match = re.search(rf"{name}\s*=\s*new vis\.DataSet\((\[.*?\])\);", html, re.DOTALL)
    assert match is not None, f"Could not find vis.DataSet for {name}"
    return json.loads(match.group(1))


def test_render_graph_html_show_only_artists_to_discover_preserves_seed_discover_edges(tmp_path: Path) -> None:
    liked_path, seed_path = _write_sample_caches(tmp_path)
    cfg = AppConfig(
        data_mode="cache",
        max_seed_artists=2,
        show_only_artists_to_discover=True,
        liked_artists_cache_path=liked_path,
        seed_likes_cache_path=seed_path,
        artists_to_discover_output_path=tmp_path / "artists_to_discover.txt",
        graph_output_path=tmp_path / "liked_artist_graph.html",
    )

    result = run_analysis(cfg)
    html = render_graph_html(result, cfg)

    nodes = _extract_vis_dataset(html, "nodes")
    edges = _extract_vis_dataset(html, "edges")

    node_ids = {n["id"] for n in nodes}
    assert node_ids == {1, 2, 20, 21}
    assert 10 not in node_ids

    edge_pairs = {tuple(sorted((e["from"], e["to"]))) for e in edges}
    assert edge_pairs == {(1, 20), (1, 21), (2, 20)}

    assert "Known artists (already liked by luigi28000) (0)" in html
    assert "Rendered: 4 nodes / 3 edges" in html


def test_render_graph_html_default_includes_known_nodes_and_all_edges(tmp_path: Path) -> None:
    liked_path, seed_path = _write_sample_caches(tmp_path)
    cfg = AppConfig(
        data_mode="cache",
        max_seed_artists=2,
        show_only_artists_to_discover=False,
        liked_artists_cache_path=liked_path,
        seed_likes_cache_path=seed_path,
        artists_to_discover_output_path=tmp_path / "artists_to_discover.txt",
        graph_output_path=tmp_path / "liked_artist_graph.html",
    )

    result = run_analysis(cfg)
    html = render_graph_html(result, cfg)

    nodes = _extract_vis_dataset(html, "nodes")
    edges = _extract_vis_dataset(html, "edges")

    assert {n["id"] for n in nodes} == {1, 2, 10, 20, 21}
    assert len(edges) == 5
    assert "Known artists (already liked by luigi28000) (1)" in html
    assert "Rendered: 5 nodes / 5 edges" in html
