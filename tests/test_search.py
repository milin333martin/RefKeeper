from refkeeper.search import Passage, rank, tokenize

PASSAGES = [
    Passage("a", "Boundary layer losses quench the detonation in narrow channels."),
    Passage("a", "The detonation velocity deficit grows with boundary layer thickness."),
    Passage("a", "Detonation quenching was recorded with schlieren photography."),
    Passage("b", "Rule induction scales linearly with the number of examples."),
    Passage("c", "Quenched detonations reinitiate downstream of the boundary."),
]


def test_stemming_joins_word_forms():
    assert tokenize("quenching quenched quenches") == ["quench"] * 3


def test_relevant_passages_rank_first_and_unrelated_are_dropped():
    chosen = rank(PASSAGES, "boundary layer detonation quenching", limit=10, per_source=10)
    assert chosen[0] == PASSAGES[0]
    assert all(passage.key != "b" for passage in chosen)


def test_cap_per_paper_keeps_other_papers_in():
    chosen = rank(PASSAGES, "detonation quenching boundary", limit=3, per_source=1)
    assert sorted(passage.key for passage in chosen) == ["a", "c"]


def test_limit_and_empty_query():
    assert len(rank(PASSAGES, "detonation", limit=2, per_source=5)) == 2
    assert rank(PASSAGES, "the and of", limit=5, per_source=5) == []
    assert rank([], "detonation", limit=5, per_source=5) == []
