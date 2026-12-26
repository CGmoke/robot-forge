"""Behavioral tests for aligned OBB routing, independent of model weights."""

import numpy as np
import pytest

from robotics_algorithm.vision.obb_routing import route_obb_predictions

ROUTES = (None, 0, 1, None, 2, None)


def candidates():
    arrays = [np.zeros((1, 11, 6), dtype=np.float32) for _ in range(3)]
    for branch, array in enumerate(arrays):
        array[:, :4, :] = branch + 1
        array[:, -1, :] = 0.1 * (branch + 1)
    return arrays


def run(arrays):
    return route_obb_predictions(arrays, class_routes=ROUTES,
                                 blend_class=3, blend_weights=(0.6, 0.3, 0.1))


def test_all_class_routes_and_complete_vectors():
    arrays = candidates()
    for label in range(6):
        arrays[0 if label == 4 else 2][0, 4 + label, label] = 0.9
    # Class 3 winner is branch 2, but the blend predicts class 0: keep winner.
    arrays[0][0, 4, 3] = 0.8
    out = run(arrays)
    for label, source in enumerate([2, 0, 1, 2, 2, 2]):
        np.testing.assert_array_equal(out[0, :, label], arrays[source][0, :, label])
    # Class 1 routes to branch 0 even though that branch has no positive score.
    assert out[0, 5, 1] == 0


def test_consensus_blends_geometry_scores_and_angle():
    arrays = candidates()
    for branch, array in enumerate(arrays):
        array[0, 7, :] = 0.9 - branch * 0.1
    expected = (arrays[0] * np.float32(0.6) + arrays[1] * np.float32(0.3)
                + arrays[2] * np.float32(0.1))
    np.testing.assert_allclose(run(arrays), expected, rtol=0, atol=1e-7)
    assert run(arrays)[0, 0, 0] == pytest.approx(1.5)
    assert run(arrays)[0, -1, 0] == pytest.approx(0.15)


def test_blend_class_alone_does_not_override_initial_route():
    arrays = candidates()
    arrays[2][0, 4, :] = 0.99  # initial class 0
    arrays[0][0, 7, :] = 0.9  # weighted blend predicts class 3
    arrays[1][0, 7, :] = 0.9
    np.testing.assert_array_equal(run(arrays), arrays[2])


def test_routes_use_frozen_initial_labels_even_when_specialist_disagrees():
    arrays = candidates()
    arrays[2][0, 5, :] = 0.99  # initial class 1 -> branch 0
    arrays[0][0, 6, :] = 0.8   # branch 0 predicts class 2; do not reroute to 1
    np.testing.assert_array_equal(run(arrays), arrays[0])


def test_ties_use_first_branch_then_first_class():
    arrays = candidates()
    for array in arrays:
        array[0, 4, :] = 0.8
        array[0, 5, :] = 0.8
    np.testing.assert_array_equal(run(arrays), arrays[0])


def test_no_mutation_or_shared_result_memory():
    arrays = candidates()
    before = [a.copy() for a in arrays]
    out = run(arrays)
    out[:] = 99
    for a, original in zip(arrays, before):
        np.testing.assert_array_equal(a, original)


def test_empty_candidates_and_batch():
    arrays = [np.zeros((2, 11, 0), dtype=np.float32) for _ in range(3)]
    assert run(arrays).shape == (2, 11, 0)
    arrays = [np.zeros((2, 11, 2), dtype=np.float64) for _ in range(3)]
    arrays[1][1, 4, :] = 0.9
    result = run(arrays)
    np.testing.assert_array_equal(result[1], arrays[1][1])
    assert result.dtype == np.float64


def test_generic_single_branch_and_class():
    a = np.zeros((1, 6, 2), dtype=np.float32)
    np.testing.assert_array_equal(route_obb_predictions([a], class_routes=[None]), a)


@pytest.mark.parametrize("alter, error", [
    (lambda a: [], ValueError),
    (lambda a: [a[0][0]], ValueError),
    (lambda a: [a[0][:, :5]], ValueError),
    (lambda a: [a[0], a[1][:, :, :2]], ValueError),
    (lambda a: [a[0].astype(int)], TypeError),
    (lambda a: [a[0], a[1].astype(np.float64)], TypeError),
    (lambda a: [np.full_like(a[0], np.nan)], ValueError),
    (lambda a: [np.full_like(a[0], np.inf)], ValueError),
    (lambda a: [np.full_like(a[0], 1.1)], ValueError),
    (lambda a: [np.full_like(a[0], -0.1)], ValueError),
])
def test_invalid_inputs(alter, error):
    with pytest.raises(error):
        route_obb_predictions(alter(candidates()), class_routes=[None] * 6)


@pytest.mark.parametrize("kwargs, error", [
    ({"class_routes": [None]}, ValueError),
    ({"class_routes": [3] * 6}, ValueError),
    ({"class_routes": [-1] * 6}, ValueError),
    ({"class_routes": [True] * 6}, TypeError),
    ({"class_routes": [1.0] * 6}, TypeError),
    ({"blend_class": 3}, ValueError),
    ({"blend_weights": [0.6, 0.3, 0.1]}, ValueError),
    ({"blend_class": 6, "blend_weights": [0.6, 0.3, 0.1]}, ValueError),
    ({"blend_class": 3.0, "blend_weights": [0.6, 0.3, 0.1]}, TypeError),
    ({"blend_class": 3, "blend_weights": [1, 0]}, ValueError),
    ({"blend_class": 3, "blend_weights": [-1, 1, 1]}, ValueError),
    ({"blend_class": 3, "blend_weights": [0.1, 0.1, 0.1]}, ValueError),
    ({"blend_class": 3, "blend_weights": [np.nan, 0, 1]}, ValueError),
    ({"class_routes": [0] * 6, "blend_class": 3,
      "blend_weights": [0.6, 0.3, 0.1]}, ValueError),
])
def test_invalid_configuration(kwargs, error):
    params = {"class_routes": ROUTES, **kwargs}
    with pytest.raises(error):
        route_obb_predictions(candidates(), **params)
