# Reproduce (planned)

After implementation during the authorized window:

```sh
# 1. Install the local VisionPsy2 runtime per LOCAL_MODEL_SETUP.md
# 2. Start the fictional repair workspace
# 3. Run the official five-case evaluator
python -m visual_operator.evaluate --suite official
```

The evaluator must record model revision, hardware, prompt, runtime configuration, screenshots, actions, inference calls, task completion, stop reason and wrong-click counts. The agent must never receive evaluator ground truth.
