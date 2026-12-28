# detector.onnx

D-FINE-M trained on Objects365, licensed under Apache-2.0
(https://github.com/Peterande/D-FINE).

Source weights: https://huggingface.co/ustc-community/dfine-medium-obj365

Changes: fine-tuned on frames from one coop seen from above (`tools/train.py`),
exported to ONNX (opset 17, fixed input 1x3x640x640) and large weights
stored as float16. They are cast back to float32 when the model is loaded.
Reproduce with `tools/export_model.py`.
