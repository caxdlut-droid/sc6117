# Connecting M11 to the main page (for the M1–M5 owner)

The M1–M5 app keeps serving the page. It forwards `/api/m11/*` to the M11 service, so the browser uses one address and no CORS is needed.

## 1. Remove the old M11 from m1_m5
- `app.py`: the `POST /api/reports/{rid}/advice` route and `m11_enabled` in `/api/health`.
- `sv/deliverables.py`: `rule_gate`, `advise` and the M11 imports (M9 / M10 move out of m1_m5 as agreed).
- `sv/prompts.py`: `M11_SYSTEM`; `sv/schemas.py`: `EvidencePoint` and `AdviceOut` if nothing else uses them.
- `sv/config.py`: `m11_enabled` / `SV_M11_ENABLED`.
- `tests/test_api.py`: the M11 part of the fake and the advice assertions.

## 2. Add the proxy
Copy `m11_proxy.py` next to `m1_m5/app.py` and add inside `create_app`, after `app = FastAPI(...)`:
```python
from m11_proxy import add_m11_proxy
add_m11_proxy(app)          # forwards /api/m11/* to M11_URL (default http://127.0.0.1:8011)
```
Add `M11_URL=http://127.0.0.1:8011` to `m1_m5/.env.example`. The proxy uses `requests`, which M1–M5 already depends on. If M11 is not running, the advice box shows "Advice unavailable (M11 service not reachable …)" and everything else works.

## 3. Change two lines in static/index.html
Before the page's own `<script>`:
```html
<script src="/api/m11/static/m11-advice.js"></script>
```
Replace the `$('adviceBtn').onclick = async () => { … }` handler with:
```js
$('adviceBtn').onclick = () => M11Advice.run($('advice'), {report: REPORT.report, reportId: REPORT.id, button: $('adviceBtn')});
```
The component uses only the page's existing classes (`.card .tag .good .warn .bad .muted .pain blockquote dl`), so it follows the page style and its light / dark theme.

## 4. Run both
```bash
cd m11   && uv run uvicorn app:create_app --factory --port 8011
cd m1_m5 && uv run uvicorn app:create_app --factory --port 8000     # open http://localhost:8000
```

## For M9 / M10
The advice fields to read are `verdict` (`proceed` / `pivot` / `drop`), `confidence`, `agreement`, `pivot_target`, `reasons` and `counter_evidence` (each with report evidence ids). The full format is `contracts/m11_advice_response.schema.json`.
