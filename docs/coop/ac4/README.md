# Handover to the AC4Coop session

This folder is what the ACU co-op reverse-engineering produced for AC4Coop. It lives in the AU-RW repository, branch
`acu-85-coop-re-plan` (GitHub issue #85).

Evidence for every rule is in the cited `docs/findings/ACU-RE-*.md` file. "Live" means observed in two running ACU
games; everything else is static (pseudocode and IDA).

## Read in this order

1. [`ac4-mapping.md`](ac4-mapping.md): where each ACU rule lands in `AC4BFSP.exe` (`bc11ad79…`, base `0x400000`).
   It covers:
   - the D-009 damage-apply recipe;
   - the P6 lead;
   - the spawner classes;
   - the table of **functions the mod has to create**.
2. [`combat.md`](combat.md): several players against the same guards. Ticket arbitration (live), damage to the
   owner, melee locks.
3. [`fight-lifecycle.md`](fight-lifecycle.md), [`health.md`](health.md),
   [`enemy-authority.md`](enemy-authority.md): the fight owner, health owner, knock-out and revive, and the
   replica-NPC rule.
4. [`enemy-identity.md`](enemy-identity.md), [`enemy-placement.md`](enemy-placement.md): identity = spawner id +
   slot (or coordinator + wave + slot); placement comes from mission data on each game.
5. [`perception.md`](perception.md): what ACU sends for awareness, and why AC4 still needs a perceivable puppet.
6. [`objectives.md`](objectives.md): the mission graph, master-only completion, and why a grow-only set is not
   enough (D-003).
7. [`session.md`](session.md), [`rates-and-time.md`](rates-and-time.md), [`player.md`](player.md),
   [`naval.md`](naval.md), [`checklist.md`](checklist.md).

## Rules to implement first (all measured or read in ACU)

1. **The host arbitrates attackers.**
   - Every guard asks the host before it attacks, and the host grants or refuses.
   - The common pool allows one attacker per player target at a time.
   - Each grant lasts a random 2–4.6 s; a release starts a cooldown of the same length.
   - Grants are applied on both games. Only the host rolls the dice.
   - Source: ACU-RE-0106, live.
2. **Hits go to the owner.** A game never applies a hit to a body it does not own. It forwards
   `(victim, attacker, kind, dir)`, the owner applies it through the AC4 `FightDamageEvent` recipe, and health or
   death comes back as an edge. Dead bodies ignore damage. Sources: ACU-RE-0092, 0106, 0109.
3. **A replica guard runs no decisions of its own.** It is driven only by the owner's intentions, while animation
   and physics keep running. Source: ACU-RE-0110.
4. **Identity is spawner id + slot,** never a pointer or a spawn order. Sources: ACU-RE-0113, 0114.
5. **Objectives are active, complete or failed, with a reset epoch.** Only the mission owner changes them.
   Source: ACU-RE-0112.

## Runtime tasks left for AC4Coop (in AC4, with its own tools)

1. Find the attacker-selection method of `FightManagerv2`.
   - Read the world cache `+0x8DC` (filled by `sub_71C1F0`) to get the instance.
   - Watch its attacker list while one guard engages.
2. Check P6:
   - does the local player have a `TargetableComponent` (vtable `0x1E455F8`) that the puppet lacks?
   - if so, attach one (factory `0x48B970`) and measure P6 again.
3. Call the D-009 recipe once on a host-owned guard from a test key, and confirm the hit lands like a local one.
   Then wire `ForwardHit`.
4. Read the meaning of `dword_4E36C9C`, which `sub_18B5AC0` stores at event `+100`.

## ACU-side leftovers (AU-RW, not needed to start AC4 work)

- Live checks not yet run:
  - perception, S5 (hooks listed in ACU-RE-0107);
  - identity at mission load, S1 (ACU-RE-0114);
  - player knock-out and revive (ACU-RE-0109).
- Many verdicts from the static sweep rest on names only. `COVERAGE.md`, section "Static sweep of 2026-11-29",
  lists them.
- Testbed tools: `tools/coop_lan/` (`regen.py` keeps NPCs alive; `ticketsample.py` dumps tickets). The launch tools
  live on branch `acu-multi-launch-direct`. Unplug the game controller before launching ACU, or it crashes at
  start.
