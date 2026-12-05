# Risk overlay

Areas where any change is High, whatever its size. The `RISK.md` path hook (`hooks/hooks.json`, `skills/assessing-risk/scripts/risk-paths.py`) flags every edit under these paths, and every edit to this file, which is always High. The table shape is in `skills/assessing-risk/SKILL.md`.

| Area | Paths | Lenses | Why |
|---|---|---|---|
| Hooks | `hooks/**`, `skills/assessing-risk/scripts/risk-paths.py` | ai-and-model, agent-actions | Hooks run in every plugin user's sessions, whatever skill is loaded |
| Risk gates | `skills/assessing-risk/**`, `skills/triaging-work/**`, `skills/configure/**` | test-integrity | Weakening a floor or a gate lowers the class of every downstream change; `configure` writes the overlays and defaults that set those gates in other repos |
