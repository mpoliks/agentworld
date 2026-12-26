import numpy as np

from .run import START, Archive


def test_age_and_tie():
    book = Archive(1)
    pop = np.tile(START, (1, 24, 1))
    pop[0, :12, 1] = 1
    score = np.zeros((1, 24))
    idx = np.array([[0, 1, 2, 12, 13, 14]])
    for g in range(153, 161):
        score[:] = int(g == 153)
        book.store(pop, score, "archive", g)
        pop[0, 0, 1] = 2

    def read(arm):
        new = np.zeros_like(pop)
        fee, *_ = book.inherit(new, arm, 160, idx, np.array([15]))
        return new[0, idx[0], 1].tolist(), fee[0]

    assert read("archive") == ([1] * 6, 0.01)
    assert read("tutor") == ([2] * 6, 0.0025)
    assert read("local")[0] == [1] * 3 + [3] * 3
    assert read("random")[0] == [3] * 6
    book.store(pop, score, "archive", 161)
    assert read("archive")[0] == [2] * 6


def test_outage():
    for arm, slots, rule in [("one_down", 8, 1), ("both_down", 0, 3)]:
        book = Archive(1)
        pop = np.tile(START, (1, 24, 1))
        pop[0, :, 1] = 1
        score = np.arange(24)[None, :]
        for g in range(217, 233):
            book.store(pop, score, arm, g)
        new = np.zeros_like(pop)
        _, count, *_ = book.inherit(new, arm, 232, np.arange(6)[None, :], None)
        assert count[0] == slots
        assert new[0, :6, 1].tolist() == [rule] * 6
        book.store(pop, score, arm, 257)
        assert np.isfinite(book.scores[:, 0]).all()
