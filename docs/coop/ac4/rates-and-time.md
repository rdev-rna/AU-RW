# AC4 spec sheet: rates, time and interest (from ACU)

For AC4Coop problem A8 (`docs/coop/AC4COOP_RE_PLAN.md` W7), and comparison with AC4's 33 kB/s puppet budget.
**Pattern-only** means AC4 can copy the rule over its own event layer.

| # | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|
| T1 | **One shared clock that starts at 0 on the host.** Clients ping at 100 ms for the first 10 replies, then every 2 s. Estimate = host time + RTT/2, averaged and applied every 500 ms. Corrections are slewed; reads never go backwards. | 0078 | Copy it as written for AC4's event layer. | pattern-only |
| T2 | **Everything is stamped with session time.** Mementos at write (newest wins), messages at send, intentions with their start time and origin. | 0084, 0083, 0116 obs 13 | Stamp each puppet state and event. Drop older state; extrapolate by age. | pattern-only |
| T3 | **One network tick per frame:** messages are flushed, then JIP work, then every memento is pushed. | 0116 obs 10, 0084 | Order AC4's send loop: events, then state. | pattern-only |
| T4 | **The game does not set rates.** Storm paces mementos (`SetRefreshRate` has no game caller). Real rates are not known. | 0116 obs 12 | Measure ACU live before quoting a budget. Until then AC4 keeps its 33 kB/s puppet budget and paces per channel itself. | pattern-only |
| T5 | **Interest is mostly "every peer".** Some classes are camera-scoped. Ownership needs scope. | 0104 | Broadcast for two players. A camera volume only if more peers or a wider world require it. | pattern-only |
| T6 | **Large state is sent in 4000-byte fragments**, reassembled by (id, peer). | 0116 obs 8–9 | Use the same rule for join blobs over UDP. | pattern-only |
| T7 | **Ownership radius is regional data** (load-distance grid, about 96 m where measured). | 0103 | Use a per-region or per-mission radius. | pattern-only |

## Open

- send rates per system and memento dirty frequencies (live: Storm `BandwidthStatsStateEvents`);
- lag compensation (not found yet);
- the meaning of the camera shape (80, 80, 40, 60, 30, 20, 5) and which classes are camera-scoped;
- the fight clock unit (owned by another agent).
