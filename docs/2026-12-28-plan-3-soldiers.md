# Operation Crucifix, Plan 3: Soldiers

**Goal:** Merczateer soldiers who fight the way the approved design describes: cover, bursts, grenades, callouts and a shared alert.

**Status (2026-12-28):** the brain and the first troop type are built and in the game; waiting for the owner's play test. The code is in `game/zscript/enemies/cx_soldier.zs`.

## Naming rule

Troop types are numbered 1 to 6 after `refs/merczateers/merczateer_1.webp` to `merczateer_6.webp`. A type gets a name or a role only from the owner. So far: 1 is "special forces", 5 is Anthony Lehane, 6 is the common rifleman.

## Built

- **The brain (`CxSoldier`),** shared by every type:
  - Idle until he sees or hears the marine. The suppressed MSP makes no noise.
  - First contact: a shout, which alerts idle soldiers within 900 units.
  - Takes the nearest free cover point the marine cannot see; one soldier per point.
  - In cover: crouched (30 high, so shots pass over low cover), stands to fire a burst, crouches again.
  - Reloads when the magazine is empty, with a shout.
  - Lobs a grenade at the marine's last known position after 2 seconds without sight of him, at 200 to 800 units.
  - Leaves cover to close in after 6 seconds without sight of him.
  - Leaves cover when the marine gets behind it or within 160 units.
  - Falls back to cover further away, once, below 35% health.
  - Flash grenades blind him for 5 seconds; smoke and chaff clouds block his sight.
- **Merczateer 6, the common rifleman (`CxMerc6`):** 60 health, bursts of 3, 30-round magazine, one grenade.
- **Cover points (`CxCoverPoint`, editor number 20100):** invisible markers placed in a map beside low cover.
- **Medical kit (`CxMedkit`, 20040):** 25 health.
- **Soldier test room (`TEST02`):** four riflemen with their backs to the start, five cover points behind crates, a tall wall in the middle. Chosen from the main menu under Mission.
- **Shouts** are a placeholder tone plus a line of text ("Contact!", "Reloading!", "Grenade out!", "Moving up!", "Falling back!").
- **Pictures** are black placeholder figures.

## Verified in the hidden test (`python tools/playprobe.py TEST02`)

A shot from the marine alerts one soldier, his shout alerts the rest, all four are crouched in cover within about a second, they stand to fire bursts, and soldiers who cannot see the marine leave cover and close in. The marine takes damage.

## Not yet verified by any test

Reloading, the grenade throw, falling back when hurt, and the effect of flash and smoke on soldiers. They compile and are for the owner's play test or a later probe.

## Not built

- Types 1 to 4: waiting for the owner to say what each does in a fight.
- Lehane (5) and Huszar: boss fights, later.
- Advancing in pairs, and flanking routes: the soldiers close in directly. Proper flanking needs route markers in the map.
- Dropped weapons or ammunition from dead soldiers: an open question from Syxx's notes.

## Rewritten for tactics, 2026-12-28

Owner after the first play test: the placeholder figures did not show which way a soldier faced, and "they're not very tactical. you looked at those other doom wads didn't you?" Claude had listed the reference mods and checked their licences but had not studied their soldier behaviour. It then read Blade of Agony's enemy base script (study only, nothing copied; its licence forbids reuse) and took three ideas from how its soldiers behave: sidestepping when the player aims at them, ducking behind any low barrier without map markers, and running from grenades. The squad behaviour below is our own design.

**Each soldier now also:**
- Crouches behind any low barrier between him and the marine, not only at marked cover points.
- Stays down for about a second when hit or when the marine's rounds land within 96 units of him.
- Sidesteps when the marine's aim is on him in the open, and moves sideways between bursts.
- Runs from live grenades he can see, with a shout.
- Hunts for the marine at the last place he saw him, then searches there for 5 seconds ("Lost him!"). He no longer knows where the marine really is.
- Fires at the last known position to keep the marine down.

**The squad:**
- Only a third of the squad moves at a time. A mover shouts "Moving!" and the nearest man in cover answers "Covering!" and fires faster.
- Movers choose cover that spreads the squad round the marine or brings them closer, so they work to the flanks.
- "Man down!" when one dies. When 40% or fewer of a squad of three or more are left, the survivors shout "Fall back!", take cover further away and stop advancing.

**Placeholder figures** are drawn in all eight directions: a green visor and rifle muzzle from the front, the rifle pointing the way he faces from the side, a grey pack and no visor from behind.

**Soldier test room:** six riflemen, twelve crates with a cover point on each side, crates out on both flanks.

**Verified in the hidden test:** contact shout and alert; three "Moving!" and "Covering!" exchanges; one soldier working round the north flank and another advancing up the middle; soldiers running from a frag grenade dropped beside them, one surviving on 8 health and falling back; a reload; "Man down!" three times and then "Fall back! Fall back!" with the survivors marked broken and in cover; a rifleman at 300 units taking 20 health off the marine in 3 seconds.

**Still not verified by a test:** the soldiers' own grenade throw, the sidestep, being pinned by near misses, and flash and smoke.
