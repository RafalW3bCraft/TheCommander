# Planned Architecture

```
User instruction
  ▼
Visual Operator workspace (React)
  ▼
Python visual agent
  ├─ Playwright screenshot capture (no DOM/text access)
  ├─ local VisionPsy2-850M inference
  ├─ candidate region / numbered overlay / crop inspection
  ├─ uniqueness and ambiguity validation
  ├─ dynamically calculated mouse/keyboard action
  ├─ fresh screenshot + visible state verification
  └─ bounded loop / stop reason / evidence report
  ▼
Independent evaluator (reads fixture state only after run)
```

Restrictions for the competition agent: no DOM selectors, hidden page text, HTML/accessibility-tree inspection, fixed click coordinates, preprogrammed positions, internal app state, fixture metadata, hidden answer labels or test-case IDs. Playwright is limited to screenshot capture and mouse/keyboard execution.
