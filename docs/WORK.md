# Work orders

`register.json` is a five-mark glass with two directly engraved pickup orders and two cuts between engravings. `tilted-sweeps.json` contains two independent turns for each camera seat and a separate pair with an inconsistent middle engraving. Submit each object in that array to `sweep`. The sample seat changes are the objects in `openings.json`. Use the first opening before releasing the plate and the second after taking the trial edge. `bench.json` contains the two manual witness registers for rerunning the seat change without a camera sweep.

Use `pick` with a distinct token per new work order. `media` decodes the same delivered bytes independently. Use `audit` to check recorded impressions and `packing` to see which are still at the bench.
