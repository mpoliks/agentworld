import numpy as np

from .repeat import GROUPS, grouped


def test_equal_groups_leave_mutation_tape_untouched():
    rng = np.random.default_rng(42)
    shocks = rng.random((8, 3, 24))
    shocks[0] = np.arange(24) / 24
    perm = np.stack([rng.permutation(24) for _ in range(3)])
    for k in GROUPS:
        actual = grouped(shocks, perm, k)
        np.testing.assert_array_equal(actual[1:], shocks[1:])
        for row in actual[0]:
            np.testing.assert_array_equal(np.sort(row), np.repeat(np.arange(k) / 24, 24 // k))
    np.testing.assert_array_equal(grouped(shocks, perm, 24), shocks)
