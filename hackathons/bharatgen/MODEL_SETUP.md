# Patram 1.5 Model Setup

## Verified model metadata (2026-12-21)
- Model: `bharatgenai/Patram1.5-7B`
- Hugging Face revision observed: `02bef1fe7f87ee19288aacca852a7314567e3d96` (last modified 2026-11-26)
- License: Apache-2.0
- Access: gated (`auto`); free under Apache-2.0 after accepting access
- Pipeline: image-text-to-text / visual document understanding
- Architecture: `Patram15ForConditionalGeneration`
- Transformers auto class: `AutoModelForImageTextToText`
- Custom code: yes (`trust_remote_code=True` required)
- Expected hardware: BF16 weights (~15.6 GB) plus activations; budget roughly **20 GB+ VRAM**. Measure actual usage on the authorized GPU.

## Runtime
Use `patram_runtime/server.py` on a private GPU host or an authorized vLLM server. Set:
- `DOCUMENT_ADAPTER=patram_transformers` with `PATRAM_BASE_URL=http://127.0.0.1:8009`, or
- `DOCUMENT_ADAPTER=patram_vllm` with `PATRAM_BASE_URL=http://127.0.0.1:<port>/v1`.
- Pin `PATRAM_MODEL_REVISION` to the exact commit SHA.

The private Transformers runtime requires the same PATRAM_API_KEY on the GPU host and every calling worker or evaluation process. Inject it through a secret store. Keep requests on loopback or behind private HTTPS. The health endpoint reports cold until the first successful model load.

Never enable `DOCUMENT_ADAPTER=test_double` in production. The application factory refuses it when `PRODUCTION=true`.

## Verification status
The real model was not loaded in this environment. The HTTP adapters are tested with controlled transports, and the test double is labelled. Run `RUN_PATRAM_GPU=1 uv run pytest tests/test_document_patram_live.py` on the authorized GPU host before claiming live verification.
