# VisionPsy Hackathon — Build Agents That See (Track 2: Computer Use)

## Official facts verified on 2026-12-21
- Official site: https://dorahacks.io/hackathon/visionpsy/detail
- Q&A: https://dorahacks.io/hackathon/visionpsy/qa
- Published submission opening: **11 January 2027, 12:00 UTC**
- Published deadline: **17 January 2027, 16:00 UTC**
- Preferred track: **Track 2 — Computer use**
- Model: https://huggingface.co/qvac/VisionPsy2-850M
- Official examples: https://github.com/tether-ai-research/qvac-visionpsy2
- Model license: Apache-2.0 (verified on model card).

## Timing decision
The official page states that projects must be built during the hackathon period. The current date is 21 December 2026. Therefore **no VisionPsy competition-specific code has been implemented yet**. This branch and package are a resumable plan for the authorized 11–17 January 2027 window.

## Planned implementation
- Local VisionPsy2-850M inference (Transformers/llama.cpp/vLLM per official examples).
- Screenshot-only visual agent with dynamic target localization and coordinate execution.
- No DOM selectors, hidden page text, accessibility tree, fixed coordinates, fixture metadata or test-case IDs in the competition agent.
- Five mandatory cases: original layout, mirrored layout, rearranged labels, missing target, identical targets.
- Independent evaluator reporting task success, correct stops, wrong clicks, actions, inference calls, time and hardware.
- Separate workspace and evidence package; existing browser sandbox controls remain unchanged.
