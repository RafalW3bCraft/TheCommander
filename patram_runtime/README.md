# Patram 1.5 GPU runtime

This separate service is the only component that loads the official
`bharatgenai/Patram1.5-7B` model. The main TheCommander API and worker never load
Torch or the 7B weights.

## Requirements

- An authorized NVIDIA GPU host with roughly 20 GB+ VRAM for BF16. Measure the
  actual footprint on your device before relying on a smaller card.
- Accepted Hugging Face access to `bharatgenai/Patram1.5-7B` (Apache-2.0, gated).
- An exact pinned `PATRAM_MODEL_REVISION` (the model API currently reports
  `02bef1fe7f87ee19288aacca852a7314567e3d96`; re-check before deployment).
- A private network path from the TheCommander document worker to this service.
  Do not expose this runtime publicly.

The Docker build uses Python 3.13 on Linux x86-64 and resolves the CUDA 13 wheels of Torch 2.15.0. Check host driver compatibility before starting it. Build from inside this directory with `docker build -t patram-runtime .`. The image build checks the CUDA build of Torch without loading the model. GPU availability and compatibility with the gated model still require a real smoke test.

## Run locally on the GPU host

```sh
cd patram_runtime
# Set PATRAM_API_KEY from the secret store on both runtime and client.
export HF_TOKEN=...                     # never commit this value
export PATRAM_MODEL_REVISION=...        # exact commit SHA
export PATRAM_LOCAL_FILES_ONLY=0        # set 1 after pre-downloading
uv sync
uv run uvicorn server:app --host 127.0.0.1 --port 8009
```

Configure the application with:

```sh
DOCUMENT_INTELLIGENCE_ENABLED=true
DOCUMENT_ADAPTER=patram_transformers
PATRAM_BASE_URL=http://127.0.0.1:8009
PATRAM_MODEL=bharatgenai/Patram1.5-7B
PATRAM_MODEL_REVISION=<exact SHA>
```

The `/read` endpoint accepts one bounded base64 image and one versioned prompt.
The runtime is a thin model wrapper; all extraction, verification, decision
routing, persistence and human review live in `commander/document_intelligence`.

## vLLM option

The official model repository includes vLLM launch instructions. When using an
authorized vLLM server, set `DOCUMENT_ADAPTER=patram_vllm` and
`PATRAM_BASE_URL=http://127.0.0.1:<port>/v1`. The application sends an
OpenAI-compatible image-before-text chat message and records the pinned model
revision separately.

## Verification status

Real GPU inference has **not** been executed in the offline development
environment. Do not describe test-double output as Patram accuracy. Run
`tests/test_document_patram_live.py` with `RUN_PATRAM_GPU=1` on the authorized
GPU host and save its evidence before claiming live verification.

## Offline runtime checks

From the repository root, run this in the runtime environment before opening the worker queue.

```sh
HF_HUB_OFFLINE=1 uv run --project patram_runtime python -m unittest patram_runtime.test_server
```

The tests use real image transforms and tensors with mocked model loading. They check rejection of unauthorized requests, handling of missing CUDA, failed initialization, image ordering and decoding of generated tokens. They do not validate recognition quality or load the gated weights.

BharatGen lists Torch 2.10.0 and Transformers 4.57.6 as its tested versions. The project selects newer packages because the dependency audit flagged both older versions. The tested offline combination uses CPU builds of Torch 2.15.0 and torchvision 0.29.2, einops 0.8.2 and Transformers 5.25.0. A real GPU and the exact Patram revision must still pass the live bill check before deployment. If the custom model code fails to load, keep the worker disabled and record the incompatibility.
