"""Verify a locally supplied ONNX routing tail using synthetic predictions.

Reads model structure, evaluates only the routing subgraph, and never downloads
weights or measures accuracy. Optional dependency: onnx.

PYTHONPATH=src python examples/verify_obb_routing.py model.onnx --report report.json
The input can also be a ZIP containing exactly one model.onnx member.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
from pathlib import Path
import zipfile

import numpy as np

from robotics_algorithm.vision.obb_routing import route_obb_predictions

logger = logging.getLogger(__name__)


def read_model_bytes(path: Path) -> bytes:
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            if archive.namelist().count("model.onnx") != 1:
                raise ValueError("expected exactly one model.onnx at ZIP root")
            return archive.read("model.onnx")
    return path.read_bytes()


def main() -> None:
    import onnx
    from onnx import helper, numpy_helper
    from onnx.reference import ReferenceEvaluator

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--single-model", type=Path, help="optional standalone model for weight comparison")
    args = parser.parse_args()
    raw = read_model_bytes(args.model)
    model = onnx.load_model_from_string(raw)
    feeds = [f"m{i}__output0" for i in range(3)]
    producers = {name: node for node in model.graph.node for name in node.output}
    initializers = {tensor.name: tensor for tensor in model.graph.initializer}
    needed = set()

    def visit(name: str) -> None:
        if not name or name in needed:
            return
        needed.add(name)
        if name in feeds or name in initializers:
            return
        if name not in producers:
            raise ValueError(f"unresolved routing input: {name}")
        for source in producers[name].input:
            visit(source)

    if len(model.graph.output) != 1:
        raise ValueError("expected one output")
    visit(model.graph.output[0].name)
    if not set(feeds).issubset(needed):
        raise ValueError("expected three detector branch outputs")
    nodes = [node for node in model.graph.node
             if any(out in needed for out in node.output)
             and not any(out in feeds for out in node.output)]
    constants = [tensor for name, tensor in initializers.items() if name in needed]
    graph = helper.make_graph(
        nodes, "routing_only",
        [helper.make_tensor_value_info(name, onnx.TensorProto.FLOAT, [None, 11, None])
         for name in feeds],
        [helper.make_tensor_value_info(model.graph.output[0].name,
                                       onnx.TensorProto.FLOAT, [None, 11, None])],
        initializer=constants,
    )
    tail = helper.make_model(graph, opset_imports=model.opset_import)
    tail.ir_version = model.ir_version
    onnx.checker.check_model(tail)
    reference = ReferenceEvaluator(tail)
    cases = []
    for seed in (0, 1, 7):
        rng = np.random.default_rng(seed)
        arrays = [rng.random((1, 11, 8400), dtype=np.float32) for _ in feeds]
        cases.append((f"random_seed_{seed}", arrays))
    cases.append(("all_scores_tied", [np.zeros((1, 11, 8), np.float32) for _ in feeds]))
    arrays = [np.zeros((2, 11, 8), np.float32) for _ in feeds]
    for i, a in enumerate(arrays):
        a[:, :4, :] = i + 1
        a[:, -1, :] = (i + 1) * 0.1
    for label in range(6):
        arrays[2][:, 4 + label, label] = 0.9
    for a in arrays:
        a[0, 7, 3] = 0.8
    arrays[0][1, 4, 3] = 0.8
    for a in arrays:
        a[:, 4:6, 6] = 0.8
    arrays[2][:, 5, 7] = 0.99
    arrays[0][:, 6, 7] = 0.8
    cases.append(("structured_two_batches", arrays))
    outcomes = []
    for name, arrays in cases:
        expected = reference.run(None, dict(zip(feeds, arrays)))[0]
        actual = route_obb_predictions(
            arrays, class_routes=(None, 0, 1, None, 2, None),
            blend_class=3, blend_weights=(0.6, 0.3, 0.1),
        )
        np.testing.assert_allclose(actual, expected, rtol=1e-6, atol=1e-6)
        outcomes.append({"name": name, "shape": list(actual.shape),
                         "max_abs_error": float(np.max(np.abs(actual - expected))),
                         "passed": True})
    report = {
        "scope": "synthetic routing subgraph equivalence; no detector inference or mAP evaluation",
        "onnx_version": onnx.__version__, "numpy_version": np.__version__,
        "model_sha256": hashlib.sha256(raw).hexdigest(), "model_bytes": len(raw),
        "routing_node_count": len(nodes),
        "observed_weights": [float(numpy_helper.to_array(initializers[f"rt_w_{i}"]))
                             for i in range(3)],
        "class_routes": [None, 0, 1, None, 2, None], "blend_class": 3,
        "cases": outcomes,
    }
    if args.single_model:
        single_raw = read_model_bytes(args.single_model)
        single = onnx.load_model_from_string(single_raw)

        def tensor_key(tensor):
            return (tensor.data_type, tuple(tensor.dims), tensor.raw_data)

        standalone = {t.name: tensor_key(t) for t in single.graph.initializer}
        comparisons = []
        for i in range(3):
            prefix = f"m{i}__"
            branch = {t.name[len(prefix):]: tensor_key(t)
                      for t in model.graph.initializer if t.name.startswith(prefix)}
            comparisons.append({
                "branch": i, "initializer_count": len(branch),
                "matching_named_tensors": sum(branch.get(k) == v for k, v in standalone.items()),
                "all_initializers_identical": branch == standalone,
            })
        report["standalone_comparison"] = {
            "sha256": hashlib.sha256(single_raw).hexdigest(),
            "initializer_count": len(standalone), "branches": comparisons,
            "scope": "initializer names, dtype, shape and raw_data only; not full graph equivalence",
        }
    text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.report:
        args.report.write_text(text, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger.info("%s", text.rstrip())


if __name__ == "__main__":
    main()
