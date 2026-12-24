"""GPU VRAM management helpers for PyTorch / CUDA stages."""

from __future__ import annotations

import gc


def release_torch_cuda_cache() -> None:
    """Trigger garbage collection and release PyTorch CUDA cache if available."""
    gc.collect()
    try:
        import torch  # type: ignore[import-not-found]

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.ipc_collect()
    except ImportError:
        pass
