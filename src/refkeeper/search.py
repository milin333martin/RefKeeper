"""Rank passages against a query with BM25. Runs locally, no network."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import NamedTuple

_STOP_WORDS = frozenset(
    """
    the and for are was were with that this from which have has had not but can
    may its their there these those into than then also such using used use between
    both been being over under more most some any all each when where while what
    will would could should our out about effect effects
    """.split()
)
_SUFFIXES = ("ations", "ation", "ings", "ing", "ies", "ed", "es", "s")
K1, B = 1.5, 0.75


class Passage(NamedTuple):
    """A stretch of text and the citation key of the paper it comes from."""

    key: str
    text: str


def _stem(word: str) -> str:
    """Crude suffix stripping so that "quenching" matches "quenched"."""
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[: -len(suffix)]
    return word


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z][a-z\-]{2,}", text.lower())
    return [_stem(word) for word in words if word not in _STOP_WORDS]


def rank(passages: list[Passage], query: str, limit: int, per_source: int) -> list[Passage]:
    """Return the best ``limit`` passages, at most ``per_source`` from one paper.

    The cap keeps one long, on-topic paper from crowding out the rest, which
    matters when the goal is a synthesis across the library.
    """
    terms = set(tokenize(query))
    if not terms or not passages:
        return []
    tokenized = [tokenize(passage.text) for passage in passages]
    average_length = sum(map(len, tokenized)) / len(tokenized) or 1.0
    containing = Counter(term for tokens in tokenized for term in terms.intersection(tokens))

    scored = []
    for passage, tokens in zip(passages, tokenized, strict=True):
        counts = Counter(tokens)
        score = 0.0
        for term in terms:
            frequency = counts.get(term, 0)
            if not frequency:
                continue
            idf = math.log(1 + (len(passages) - containing[term] + 0.5) / (containing[term] + 0.5))
            norm = frequency + K1 * (1 - B + B * len(tokens) / average_length)
            score += idf * frequency * (K1 + 1) / norm
        if score > 0:
            scored.append((score, passage))
    scored.sort(key=lambda item: item[0], reverse=True)

    chosen: list[Passage] = []
    taken: Counter[str] = Counter()
    for _score, passage in scored:
        if taken[passage.key] < per_source:
            chosen.append(passage)
            taken[passage.key] += 1
        if len(chosen) == limit:
            break
    return chosen
