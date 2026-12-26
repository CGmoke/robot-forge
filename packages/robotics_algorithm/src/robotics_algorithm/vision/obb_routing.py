"""Route aligned, decoded OBB candidates before confidence filtering and NMS.

This is an independently rewritten NumPy reference, not a model runner. Candidate
index, coordinate system, class order and angle convention must match across
branches. Routing selects complete candidate vectors, not individual scores.
"""

from __future__ import annotations

from collections.abc import Sequence
from numbers import Integral

import numpy as np

__all__ = ["route_obb_predictions"]


def route_obb_predictions(
    branches: Sequence[np.ndarray],
    *,
    class_routes: Sequence[int | None],
    blend_class: int | None = None,
    blend_weights: Sequence[float] | None = None,
) -> np.ndarray:
    """Select a branch per candidate, then apply fixed class routes.

    参数
    ----
    branches:
        Nonempty sequence of floating arrays shaped ``(B, 4 + C + 1, N)``:
        decoded ``cx, cy, w, h``, C class probabilities, then angle in radians.
        Arrays must have identical shape/dtype and aligned candidate indices.
        Scores must be finite probabilities, not logits; no objectness channel.
    class_routes:
        C entries. An integer selects that branch for the class predicted by
        the initial winner; None keeps the winner. Highest per-candidate class
        score wins initially, with the lowest branch index breaking ties.
    blend_class:
        Optional class using a weighted complete candidate only when both the
        initial winner and weighted candidate predict this class. Its route
        must be None. Class argmax ties choose the lowest class index.
    blend_weights:
        One finite nonnegative weight per branch, summing to one. Required
        exactly when blend_class is set. Includes geometry and angle channels;
        linear angle blending is meaningful only away from angle wraparound.

    返回
    ----
    np.ndarray
        A new array of the same shape/dtype; inputs are not modified. Routing
        decisions are frozen from the initial winner, even if the selected
        specialist predicts another class. Apply thresholding and rotated NMS
        afterwards; neither operation is performed here.

    异常
    ----
    TypeError
        Non-floating input, non-integer route/class, or mixed array dtypes.
    ValueError
        Invalid shape, scores, branch index, class or blending configuration.

    Examples
    --------
    >>> a = np.zeros((1, 7, 1), dtype=np.float32)  # two classes
    >>> b = a.copy()
    >>> a[0, 4, 0], b[0, 5, 0] = 0.9, 0.8
    >>> out = route_obb_predictions([a, b], class_routes=[1, None])
    >>> float(out[0, 5, 0]) > 0.79  # route class 0 to branch 1
    True
    """
    arrays = [np.asarray(branch) for branch in branches]
    if not arrays:
        raise ValueError("at least one branch is required")
    first = arrays[0]
    if first.ndim != 3 or first.shape[1] < 6 or first.shape[0] < 1:
        raise ValueError("expected (B, 4 + C + 1, N), with B >= 1 and C >= 1")
    classes = first.shape[1] - 5
    for array in arrays:
        if not np.issubdtype(array.dtype, np.floating):
            raise TypeError("branches must contain floating arrays")
        if array.shape != first.shape:
            raise ValueError("branch shapes must match, including candidate count")
        if array.dtype != first.dtype:
            raise TypeError("branch dtypes must match")
        if not np.isfinite(array).all():
            raise ValueError("all candidate values must be finite")
        scores = array[:, 4:-1, :]
        if np.any((scores < 0) | (scores > 1)):
            raise ValueError("class scores must be probabilities in [0, 1]")
    routes = tuple(class_routes)
    if len(routes) != classes:
        raise ValueError("one route is required per class")
    for route in routes:
        if route is not None:
            if isinstance(route, bool) or not isinstance(route, Integral):
                raise TypeError("routes must be integer branch indices or None")
            if not 0 <= route < len(arrays):
                raise ValueError("route branch index is out of range")
    if (blend_class is None) != (blend_weights is None):
        raise ValueError("blend_class and blend_weights must be supplied together")
    weights = None
    if blend_class is not None:
        if isinstance(blend_class, bool) or not isinstance(blend_class, Integral):
            raise TypeError("blend_class must be an integer")
        if not 0 <= blend_class < classes or routes[blend_class] is not None:
            raise ValueError("blend_class must be in range and have route None")
        weights = np.asarray(blend_weights, dtype=first.dtype)
        if (weights.shape != (len(arrays),) or not np.isfinite(weights).all()
                or np.any(weights < 0) or not np.isclose(weights.sum(), 1, rtol=0, atol=1e-6)):
            raise ValueError("weights must be nonnegative, finite and sum to one")

    # Strict > preserves the earlier branch when confidence scores tie.
    winner = first.copy()
    best_score = first[:, 4:-1, :].max(axis=1, keepdims=True)
    for array in arrays[1:]:
        score = array[:, 4:-1, :].max(axis=1, keepdims=True)
        winner = np.where(score > best_score, array, winner)
        best_score = np.maximum(best_score, score)
    predicted_class = winner[:, 4:-1, :].argmax(axis=1, keepdims=True)
    result = winner.copy()
    if weights is not None:
        # Preserve graph arithmetic order: (w0*x0 + w1*x1) + w2*x2.
        blended = arrays[0] * weights[0]
        for array, weight in zip(arrays[1:], weights[1:]):
            blended = blended + array * weight
        blend_label = blended[:, 4:-1, :].argmax(axis=1, keepdims=True)
        use_blend = (predicted_class == blend_class) & (blend_label == blend_class)
        result = np.where(use_blend, blended, result)
    for label, route in enumerate(routes):
        if route is not None:
            result = np.where(predicted_class == label, arrays[route], result)
    return result
