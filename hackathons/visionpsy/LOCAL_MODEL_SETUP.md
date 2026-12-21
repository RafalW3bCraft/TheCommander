# Local VisionPsy2 Model Setup

## Verified model facts
- Model: `qvac/VisionPsy2-850M`
- License: Apache-2.0
- Parameters: ~850M
- Backbone: Qwen3.5-0.8B hybrid Gated DeltaNet/full attention + native Qwen3.5 vision encoder
- Precision: BF16 (GGUF 4-bit builds available)
- Requirements: Python ≥3.10, `transformers>=5.9`, PyTorch ≥2.4, `torchvision`
- No `trust_remote_code` required.
- Official prompt rule: place the **image before the text** in the user message and keep `enable_thinking=False`.

## Planned local setup
```python
from transformers import AutoModelForImageTextToText, AutoProcessor
model_id = "qvac/VisionPsy2-850M"
processor = AutoProcessor.from_pretrained(model_id)
model = AutoModelForImageTextToText.from_pretrained(
    model_id, dtype=torch.bfloat16, device_map="auto"
)
messages = [{"role": "user", "content": [
    {"type": "image", "url": "screen.png"},
    {"type": "text", "text": instruction},
]}]
inputs = processor.apply_chat_template(
    messages, add_generation_prompt=True, tokenize=True,
    return_dict=True, return_tensors="pt", enable_thinking=False
).to(model.device)
```

No local inference has been executed yet; the event window has not opened.
