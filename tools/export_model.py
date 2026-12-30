"""Exports a model for the app.

uv run --python 3.13 --with torch,torchvision,transformers,onnx,onnxscript,pillow tools/export_model.py [model] [out.onnx]

Without arguments it rebuilds the default model in the app from the original weights.
`data/model` exports the result of tools/train.py to `data/model.onnx`, which can be
uploaded in the web interface of the app.
"""

import sys
from pathlib import Path

import numpy as np
import onnx
import torch
from onnx import TensorProto, helper, numpy_helper
from transformers import DFineForObjectDetection

if len(sys.argv) > 1:
    SOURCE = sys.argv[1].rstrip("/")
    OUT = Path(sys.argv[2] if len(sys.argv) > 2 else f"{SOURCE}.onnx")
else:
    SOURCE = "ustc-community/dfine-medium-obj365"
    OUT = Path(__file__).parent.parent / "coop_tracker" / "model" / "detector.onnx"


class Wrapper(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, x):
        out = self.model(pixel_values=x)
        return out.logits, out.pred_boxes


model = DFineForObjectDetection.from_pretrained(SOURCE)
torch.onnx.export(
    Wrapper(model.eval()),
    (torch.rand(1, 3, 640, 640),),
    str(OUT),
    input_names=["images"],
    output_names=["logits", "boxes"],
    opset_version=17,
    dynamo=False,
)

# Store large weights as float16 to keep the file under GitHub's 50 MB warning.
proto = onnx.load(OUT)
graph, casts, weights = proto.graph, [], []
for tensor in graph.initializer:
    a = numpy_helper.to_array(tensor)
    if a.dtype == np.float32 and a.size > 1024 and np.abs(a).max() < 60000:
        half = f"{tensor.name}_fp16"
        weights.append(numpy_helper.from_array(a.astype(np.float16), half))
        casts.append(helper.make_node("Cast", [half], [tensor.name], to=TensorProto.FLOAT))
    else:
        weights.append(tensor)
nodes = casts + list(graph.node)
del graph.initializer[:], graph.node[:]
graph.initializer.extend(weights)
graph.node.extend(nodes)
onnx.checker.check_model(proto)
onnx.save(proto, OUT)
