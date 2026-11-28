"""Oracles independent of the code under test: brute-force enumeration and hand-computed tables."""

from itertools import combinations

import numpy as np

from lastword import postaudit


def test_conditional_loglik_matches_enumeration():
    rng = np.random.default_rng(0)
    sizes = [2, 3, 5, 4]
    x = rng.normal(size=(sum(sizes), 2))
    y = np.array([1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 1, 0, 0, 1], float)
    beta = np.array([0.7, -0.4])
    pos, brute, i = [], 0.0, 0
    for s, n in enumerate(sizes):
        eta, obs = x[i : i + n] @ beta, y[i : i + n]
        subsets = [sum(eta[list(c)]) for c in combinations(range(n), int(obs.sum()))]
        brute += float(eta @ obs) - np.log(np.exp(subsets).sum())
        pos += [(s, j) for j in range(n)]
        i += n
    got = postaudit.cl_loglik(beta, x, y, np.array(pos), (len(sizes), max(sizes)))
    assert abs(got - brute) < 1e-9


def test_conditional_logit_on_matched_pairs():
    # 1:1 pairs: the conditional estimate of the odds ratio is (pairs where only the green one
    # resolved) / (pairs where only the other one resolved) = 30 / 10
    rows = []
    for t in range(40):
        g = t < 30
        rows.append({"instance_id": f"t{t}", "submission": "a" if t % 2 else "b", "state": "green", "resolved": g})
        rows.append({"instance_id": f"t{t}", "submission": "b" if t % 2 else "a", "state": "red", "resolved": not g})
    fit = postaudit.conditional_logit(rows, "red")
    assert abs(fit["or"] - 3.0) < 1e-3
    assert abs(fit["se"] - (1 / 30 + 1 / 10) ** 0.5) < 2e-2  # the entry effect costs a little precision


def test_conditional_logit_drops_what_carries_no_information():
    rows = []
    for t in range(12):
        rows.append({"instance_id": f"t{t}", "submission": "a" if t % 2 else "b", "state": "green", "resolved": t < 9})
        rows.append({"instance_id": f"t{t}", "submission": "b" if t % 2 else "a", "state": "red", "resolved": t >= 9})
    extra = [{"instance_id": "same", "submission": s, "state": st, "resolved": True} for s, st in (("a", "green"), ("b", "red"))]
    extra += [{"instance_id": f"t{t}", "submission": "always", "state": "green", "resolved": True} for t in range(12)]
    assert postaudit.conditional_logit(rows + extra, "red")["or"] == postaudit.conditional_logit(rows, "red")["or"]


def test_model_clusters_merge_by_tag_and_by_pair():
    old, new = postaudit.stats.SAME_MODEL[1]  # Claude 4.5 Opus under two harness versions, different tags
    meta = {old: {"tags": {"model": ["x-1"]}}, new: {"tags": {"model": ["x-2"]}}, "c": {"tags": {"model": ["X 1"]}}, "d": {"tags": {"model": ["other"]}}}
    got = postaudit.model_clusters([meta])
    assert got[old] == got[new] == got["c"] != got["d"]


def test_mantel_haenszel_odds_ratio_and_risk_difference_by_hand():
    def cell(task, state, resolved, n):
        return [{"instance_id": task, "submission": "e", "state": state, "resolved": resolved}] * n

    rows = (cell("t1", "green", True, 8) + cell("t1", "green", False, 2) + cell("t1", "red", True, 3) + cell("t1", "red", False, 7)
            + cell("t2", "green", True, 5) + cell("t2", "green", False, 5) + cell("t2", "red", True, 1) + cell("t2", "red", False, 4))
    got = postaudit.mh2(rows, "green", "red", {"e": 0}, {"e": "e"}, b=10)
    # OR = (8*7/20 + 5*4/15) / (2*3/20 + 5*1/15); RD weights n1*n0/n = 5 and 10/3: (5*0.5 + (10/3)*0.3) / (5 + 10/3)
    assert abs(got["or"] - (56 / 20 + 20 / 15) / (6 / 20 + 5 / 15)) < 1e-12
    assert abs(got["rd"] - 0.42) < 1e-12


def test_ratio_of_odds_ratios_point_value():
    def cell(task, sub, state, resolved, n):
        return [{"instance_id": task, "submission": sub, "state": state, "resolved": resolved}] * n

    a = cell("t", "m1", "green", True, 6) + cell("t", "m1", "green", False, 4) + cell("t", "m1", "red", True, 5) + cell("t", "m1", "red", False, 5)
    b = cell("u", "m2", "green", True, 9) + cell("u", "m2", "green", False, 1) + cell("u", "m2", "red", True, 5) + cell("u", "m2", "red", False, 5)
    got = postaudit.ratio_two_way(a, b, "red", {"m1": "m", "m2": "m"}, b=5)
    assert abs(got["ratio"] - 9.0 / 1.5) < 1e-12
