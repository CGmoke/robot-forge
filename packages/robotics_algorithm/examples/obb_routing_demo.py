"""Synthetic demonstration, not competition predictions or accuracy evidence.

Run from packages/robotics_algorithm:
    PYTHONPATH=src python examples/obb_routing_demo.py
"""

import logging

import numpy as np

from robotics_algorithm.vision.obb_routing import route_obb_predictions

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    rng = np.random.default_rng(7)
    branches = [rng.random((1, 11, 8), dtype=np.float32) for _ in range(3)]
    routed = route_obb_predictions(
        branches,
        class_routes=(None, 0, 1, None, 2, None),
        blend_class=3,
        blend_weights=(0.6, 0.3, 0.1),
    )
    assert routed.shape == (1, 11, 8)
    logger.info("Synthetic routing OK: %s; no model inference or mAP evaluation", routed.shape)


if __name__ == "__main__":
    main()
