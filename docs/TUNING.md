# Movement tuning

All numbers are constants at the top of `game/zscript/player/cx_pathfinder.zs`. Time is in tics (35 per second); distance in map units (a marine is 56 tall).

| Constant | Value | Meaning |
| --- | --- | --- |
| Player.JumpZ | 8 | Jump strength; a plain jump rises about 36 units |
| AIR_JUMPS | 1 | Extra jumps in the air |
| AIR_JUMP_SPEED | 11.0 | Strength of the double jump; rises about 60 units |
| normforwardmove (mapinfo.txt) | 0x19 | Base speed, about 8.3 units a tic (Doom's walk) |
| SPRINT_FACTOR | 1.8 | Speed multiplier while Shift is held: about 15 (Doom's run is 16.6) |
| DASH_SPEED | 20.0 | Dash speed |
| DASH_COOLDOWN | 52 | Tics before the next dash |
| SLIDE_TICS | 24 | Longest slide |
| SLIDE_SPEED | 16.0 | Speed at the start of a slide |
| SLIDE_MIN_SPEED | 10.0 | Speed needed to start a slide (a walk is about 8) |
| SLIDE_DECAY | 0.96 | Share of speed kept each tic of a slide |
| CLIMB_REACH | 64.0 | Highest ledge above the feet that can be climbed |
| CLIMB_COOLDOWN | 12 | Tics between climbs |
| LEAN_DISTANCE | 30.0 | How far the view moves sideways |
| LEAN_ROLL | 14.0 | View tilt in degrees at full lean |
| LEAN_STEP | 0.2 | How fast the lean eases in, per tic |

## Wall running and grappling hook

Constants at the top of `game/zscript/player/cx_pathfinder.zs`.

| Constant | Value | Meaning |
| --- | --- | --- |
| WALLRUN_TICS | 70 | Longest run along one wall (2 seconds); refills on landing or a wall jump |
| WALLRUN_SPEED | 15 | Speed along the wall (the sprint speed) |
| WALLRUN_MIN_SPEED | 7 | Slower than this in the air and the run does not start |
| WALLRUN_SINK | 0.25 | How fast he sinks while running, per tic |
| WALLRUN_ROLL | 10 | View tilt away from the wall, degrees |
| WALLCLIMB_TICS / SPEED | 22 / 7 | Run up a wall: about 150 units of height; refills on landing only |
| WALLJUMP_PUSH / UP | 9 / 9 | Kick off the wall |
| GRAPPLE_RANGE | 1100 | Reach of the hook |
| GRAPPLE_PULL | 1.8 | Pull per tic |
| GRAPPLE_MAX_SPEED | 26 | Speed cap on the line |
| GRAPPLE_TICS | 105 | Longest hold (3 seconds) |
| GRAPPLE_COOLDOWN | 70 | Recharge after letting go (2 seconds) |

## Weapons

Constants at the top of each class in `game/zscript/weapons/` (wrist shotgun: `cx_pathfinder.zs`). Fire rate is set by the tic counts in each weapon's Fire state.

| Weapon | Rounds | Damage | Spread | Notes |
| --- | --- | --- | --- | --- |
| MSP | 15 | 17 (14 suppressed) | 1.5 | Semi-automatic; reload 32 tics |
| MBR Classic | 30 | 22 | 2.0 | Automatic, 4 tics a round; reload 50; bayonet 70 damage, reach 88 |
| M1897 | 5 | 9 pellets of 7 | 5.0 (slam 8.5) | 27 tics a shot, slam fire 13; 14 tics a shell to load |
| AN-MG | 100 | 24 | 5.0 (braced 1.5) | 3 tics a round; reload 110; braced speed 0.5 |
| Wrist shotgun | 3 | 6 pellets of 8 | 4 | 12 tics between shots; reload 70 |
| HE frag | | 160 | radius 192 | Fuse 105 tics for every grenade |
| Concussion | | 40 | radius 200 | Push 6000 over 256 |
| Flash | | none | range 640 | Whites out the view for 120 tics |
| IR smoke | | none | | 100 puffs, one every 5 tics |
| Flare | | none | light radius 320 | Burns 1050 tics (30 seconds) |

## Play test checklist (test room)

Keys: Shift sprint (hold), Alt dash, Q and E lean, F use, crouch while running to slide, jump again in the air to double jump, hold jump against a ledge to climb.

1. Step (24 high): walk up it without jumping.
2. Ledge (56 high): a plain jump does not reach; jump and hold jump against it climbs on.
3. Platform (100 high): double jump, then hold jump against the edge to climb on.
4. Trench (400 across): a plain running jump falls in; a jump plus dash, or a double jump, crosses.
5. Trench, inside: climb back out at the wall.
6. Pillar: lean left and right around it; the view must not pass through the wall.
7. Lean at the edge of the trench: the player must not fall in.
8. Slide: run, press crouch; it should carry further than a crouch-walk and stop when crouch is released.
9. Dash while standing still goes forward; dash while strafing goes sideways.

## Owner's notes

### 2026-12-28, first play test

- E did not lean right: E was the engine's default "use" key. The game now ships its own default keys (E lean right, Q lean left, Shift dash, F use) and the marine always runs.
- Double jump was almost nothing and hard to tell from a jump: it used the plain jump strength (8). Now its own number, 11, with a booster sound. The dash has a sound too.
- Leans barely leaned: distance 14 to 30, tilt 8 to 14 degrees.

### 2026-12-28, second play test

- "Running around lightning fast": making the marine always run set his only speed to Doom's full run (16.6 units a tic). Now one speed of about 12.5; dash 22 to 20, slide 18 to 16 to match.

### 2026-12-28, third play test

- "Way too fast, faster than the previous sprint": Shift had become the dash key, so holding it out of habit fired a 20-unit burst on top of a faster base speed. Now: base speed back to the first build's walk, Shift is sprint again (held, 1.8 times), and the dash moved to Alt.

### 2026-12-28, fourth play test

- Owner: speeds feel right; lean and double jump are good. Approved: walk 8.3, sprint 1.8 times, AIR_JUMP_SPEED 11, LEAN_DISTANCE 30, LEAN_ROLL 14.
- Not yet reported on: slide, ledge climb, dash on Alt, and the five stations.

### 2026-12-28, fifth play test

- Owner: slide, ledge climb and dash all work. All movement approved; plan 1 is complete.

### 2026-12-28, dash key

Owner: no dash on Alt; dash is a double tap of Shift (two presses within DASH_TAP_TICS = 10 tics, about 0.3 seconds). Holding Shift after the second tap carries on sprinting.

### 2026-12-28, main guns did no damage

Owner, third report: targets do not flash for the main guns. Cause, found with the hidden test (`python tools/playprobe.py`): the weapon classes named their damage constant `DAMAGE`, and inside a weapon's states the engine reads that name as its own built-in damage value, which is 0. Every main gun, the frag grenade, the concussion grenade and the plasma fire were doing no damage at all. The constants are now `SHOT_DAMAGE` and `BLAST_DAMAGE`. The guns also no longer use the engine's aim assistance: shots go where the crosshair points.

Rule for this project: never name a constant after an engine property (Damage, Speed, Health, Radius, Height, Mass, Scale, Alpha, Angle, Pitch).

Same day: grapple moved to T; dash made snappier (DASH_SPEED 20 to 28, DASH_COOLDOWN 52 to 40).

## Soldiers

Constants at the top of `CxSoldier` in `game/zscript/enemies/cx_soldier.zs`; per-type numbers in each type's Default block.

| Number | Value | Meaning |
| --- | --- | --- |
| Merc 6 Health | 60 | About three rifle rounds |
| Merc 6 Speed | 11 | Units per step, a step every 2 tics |
| Merc 6 BurstSize / ShotPower / ShotSpread | 3 / 5 / 6.0 | Rounds per burst, damage per round, degrees of scatter |
| ALERT_RANGE | 900 | How far a shout carries |
| COVER_RANGE | 700 | How far he will run for cover |
| HUNT_AFTER_TICS | 210 | Seconds x 35 in cover without sight before he closes in |
| GRENADE_AFTER_TICS / MIN / MAX | 70 / 200 / 800 | When and how far he throws |
| FALL_BACK_HEALTH | 0.35 | Share of health at which he falls back |
| Hide time | 30 to 80 tics | How long he stays down between bursts |

### Soldiers fire over their cover (2026-12-28)

Owner: "the cover is blocking their fire". Cause: a standing soldier fired from 36 units up, below the top of the 40-unit crates. Fixed with `MUZZLE_RAISE = 14` in `cx_soldier.zs` (muzzle at 50). Rule for maps: cover a soldier fires over must be lower than 50 units; 40 is the standard crate.

Hidden test, marine straight across a crate from a rifleman, after 10 seconds: before 95 health, after 25.
