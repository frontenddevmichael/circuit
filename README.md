# Circuit Lab (SLAA067)
Interactive presentation of the nine circuits in TI SLAA067. Every number and every graph point is calculated by
Python (`python/circuits.py`, functions only). The browser runs it with Pyodide; React + Recharts only draw the result.

## Run
```
npm install
npm run dev          # http://localhost:5173
npm run build && npm run preview
npm run test:py      # report examples + coupled-slider laws
```
## Present
- Right / Left arrow or Space: step through the "Say this" lines (moves to the next circuit at the end). The notes sit in the black band at the bottom.
- Up / Down or 1-9: change circuit. P: presenter mode. T: light/dark. F: full screen.
## Coupled sliders
Sliders marked with a chain icon and a diamond handle are linked. Move any slider and the linked ones follow so the circuit's law stays true
(V = I x R, drops add to the battery, Iin = I2 + I3 + I4, VD from R2, I1 x R1 = I2 x R2, VTH/RTH from R1/R2, VO from V2, IB from VIN).
Hatched track ends are values that are not reachable right now. The rules live in `python/circuits.py` (`couple_*` and `step`).
## Deploy
`npm run build`, then upload `dist/` to Vercel/Netlify (static, no server). Python files also run on plain CPython.

## Verification
- `npm run test:py`: report examples, slider extremes, and random drags on every linked slider (laws must hold, no value out of range).
- `python tests/verify_independent.py`: independent numpy solver. It flags the switch when RC x IL exceeds 12 V (the off output goes below ground in the model); this was already in the original model.
- `python tests/ui_check.py` (with `npm run preview` running): drives the real UI in headless Chromium.
