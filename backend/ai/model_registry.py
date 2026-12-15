from contextlib import asynccontextmanager
import os
import torch
from fastapi import FastAPI
from .runtime import load_runtime


model_state = {}

@asynccontextmanager
async def lifespan(app: FastAPI):

    torch.set_num_threads(max(1, min(4, int(os.environ.get("FM_CPU_THREADS", "1")))))
    model_state.update(load_runtime())

    print("=" * 45)
    print("FetalMetrics-AI Backend Started")
    print("Model:", model_state["code"])
    print(
        "Checkpoint epoch:",
        model_state["epoch"],
    )
    print(
        "Image input size:",
        model_state["image_size"],
    )
    print("Research API: Registered")
    print("Studies API: Registered")
    print("Clinical use: NOT VALIDATED")
    print("=" * 45)

    try:
        yield
    finally:
        model_state.clear()
