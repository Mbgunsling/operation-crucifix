# Roster (designed for this game, 2026-12-29)

Owner's order: no supplied artwork in the game, no numbered types; Claude designs the roster. All of this is open to change.

## Merczateers (all black kit)
| Type | Class | Reads as | Fights like |
| --- | --- | --- | --- |
| Trooper | CxTrooper | helmet, gas mask, amber lenses, rifle | the line: cover, three-round bursts, one grenade |
| Raider | CxRaider | bare head, green night sight, suppressed carbine | fast and accurate, flanks, two grenades |
| Breacher | CxBreacher | helmet, face shield, red shoulders, shotgun | closes fast, heavy hit up close, wild at range |
| Marksman | CxMarksman | brimmed hat, cape, long scoped rifle | slow single shots that hurt, placed on high ground |
| Gunner | CxGunner | big closed helmet, amber visor, plate, machine gun | tough and slow, long bursts, holds ground |

## Alliance Navy
| Type | Class | Reads as |
| --- | --- | --- |
| Marine | CxMarine | red plate and helmet, black suit, rifle |

## Where the sprites come from
Models and poses: tools/blender/soldiers.py (headless Blender) -> renders/soldiers -> tools/figures.py turns each render into a sprite (48 colours, hard edges) -> game/sprites. Twelve frames: ready, cover, fire, hit, down, four walk steps, aim, two fall steps; eight directions.

## 2026-12-29, second pass

- **Breacher rushes.** He ignores cover, runs straight at the marine and fires a seven-pellet blast inside 240 units.
- **Soldier models refined** (Cirius): shaped bodies, real kit per type, hands solved onto weapons. Same rig, same frames.
- **First-person weapons come from the owner's armory** (owner's order, 2026-12-29), rendered by `tools/blender/weapons.py`
  into `renders/weapons`, drawn dead centre: MSP = MSP; MBR Classic = MBR rifle with black furniture and the BAK;
  AN-MG = SARGE with the long barrel, 400 box and solid stock. The trench gun uses the armory's M870 (17 in) as a stand-in:
  the armory has no M1897.
- **Map one forest** (`tools/make_e1m1.py`): about 170 by 115 cells, rolling ground (hills to about 190 units, never steeper
  than one 8-unit step a cell), two ways to the camp and to the checkpoint, six side alleys and dead ends, four untrodden
  secret paths to caches, ten ambush thickets that drop as the marine passes, fallen trunks, mounds, hollows, boulders,
  stumps, dead trees, about 2,200 bushes and ferns, 90 soldiers, 45 medical kits.

## 2026-12-29, studio audit round

A fresh Cirius audited the sprites and a fresh Mox-Bot the screens against the Alliance Navy Brand Identity card. Applied:
- Weapons: 0.8 scale, front sight just under the crosshair, brightened, smaller coloured muzzle flash, fingered gloves, a
  separate bayonet-thrust render for the MBR.
- Soldiers: Breacher no longer reads as a Marine (no crest, brass bandolier, dark shoulders); Marine red from all sides;
  Trooper olive bedroll; Raider green strip on the back of the headset; flash hidden from behind; four more rows kept so
  boots are not cropped.
- Screens: Barlow Condensed Bold lettering, paper text (#f0ebdf), marine red #b60001 as decoration only, pale gold #ffebaf;
  briefing rebuilt at 2x with the real route; menu rows no longer overlap; radio lines shortened to fit; crosshair on an even
  canvas and not drawn when the engine's own is on; full-size HUD digits.
- Not applied: hiding the two range rooms from the episode menu (the owner uses them); bush and drop pod touch-ups.

## Ally looks (owner, 2026-12-29)

Three distinct Marine sprite sets are needed, one per episode's player and squad:

- **Pathfinder** (episode 1): light forward recon Marine. Red armour, possibly with green paint tiger stripes.
- **Standard Marine** (episode 2): the assault Marine in red armour with the grav pack.
- **Hellhawk** (episode 3): heavily armoured Marine. Darker red base with bright orange and yellow flames painted on the armour; jetpack.

Not built yet: the game still uses one Marine set (CXMA) for all allies.
