"""Quantized MiniLM inference for small CPU-only hosts."""

from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


class CompactEncoder:
    def __init__(self, path: Path):
        self.tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=256)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1
        opts.enable_cpu_mem_arena = False
        self.session = ort.InferenceSession(
            str(path / "model.onnx"), opts, providers=["CPUExecutionProvider"]
        )

    def encode(self, texts):
        vectors = []
        for text in texts:
            tokens = self.tokenizer.encode(text)
            inputs = {
                "input_ids": np.asarray([tokens.ids], dtype=np.int64),
                "attention_mask": np.asarray([tokens.attention_mask], dtype=np.int64),
                "token_type_ids": np.asarray([tokens.type_ids], dtype=np.int64),
            }
            # One unpadded sequence at a time to bound peak attention memory.
            hidden = self.session.run(None, inputs)[0][0]
            pooled = hidden.mean(axis=0)
            vectors.append((pooled / max(np.linalg.norm(pooled), 1e-12)).tolist())
        return vectors
