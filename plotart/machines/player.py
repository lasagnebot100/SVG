"""The plot simulation as one self-contained web page: stroke by stroke, in real proportions."""
from __future__ import annotations

import html
import json
from pathlib import Path

from .job import Job


def player_html(job: Job) -> str:
    film = json.dumps(job.timeline(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page = (Path(__file__).parent / "player.html").read_text(encoding="utf-8")
    return page.replace("__TITLE__", html.escape(job.title)).replace("__FILM__", film)
