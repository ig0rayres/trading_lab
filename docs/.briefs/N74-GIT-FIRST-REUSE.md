---
sprint_id: N74
---

| Capability | Upstream / local | Decision |
|------------|------------------|----------|
| Research once | `src/v4_run_once.py` `build()` | **reuse** |
| Persist JSON | `atomic_json` | **reuse** |
| Universe | `config/universe.json` | **reuse** |
| Orders | — | **never**; `orders_sent=0` |