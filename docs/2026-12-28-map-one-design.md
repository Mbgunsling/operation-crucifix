# Operation Crucifix: design for the first release (map one)

Approved by the owner in conversation on 2026-12-28.

## 1. The game

A Doom-style first-person shooter about Operation Crucifix: the Alliance Navy's invasion of the planet Graznovia after the Merczateers PMC staged a coup against the United Colonies-aligned government and tried to secede. It was a hard, pitched fight against a dug-in enemy that ended in a major AN victory on 07.07.

- **Engine:** UZDoom 5.0 or later (the successor to GZDoom). Shipped as a standalone game with its own base file; no Doom files are needed and no Doom art, sound or maps are used.
- **Code:** our own ZScript. One outside library is a candidate: ZMovement (credit required), and only after its terms are confirmed in its download. Every other mod in `REFERENCES.md` is study-only.
- **Engine changes:** none. The stock engine is used as it is, so the GPL places no duty on the game's own files.
- **Tone:** a grounded war story. No over-the-top gore, no finishers.

## 2. Release order

1. **Map one** (this document): one polished Pathfinder map that proves the feature list in section 5.
2. **Episode one:** the Pathfinder's hunt for the orbital jammer relay.
3. **Campaign:** episodes two and three.

### Campaign outline (for context; only map one is specified here)

| Episode | Marine | Pack | Story |
| --- | --- | --- | --- |
| 1 | Pathfinder (light forward recon) | Butt booster: double jump and dash | Dropped from orbit by pod to find and destroy a Merczateer orbital jammer relay facility |
| 2 | Assault marine | Grav pack: moon-like gravity for the wearer | Assaults Merczateer bases across towns, forests, farms, fields and cliffs |
| 3 | Hellhawk (super heavy assault, penitentiary squad) | Jetpack | The final assault on Graznovik, the brutalist capital. Defeats Anthony Lehane and Lurdan Huszar, who both survive. A storm of Strangelove bombs lands in the distance during the boss fight |

The player is always a nameless marine with other marines fighting alongside. Vehicles and aircraft (Merczateer dirtbikes, humvees, Russian tanks, ABATS, Uriel; AN Razors and fleet ships) are enemies and set pieces only; the player never drives. Jets from both sides fight overhead throughout.

## 3. Map one: the Pathfinder's landing

Night. About 15 to 20 minutes of play.

1. **Landing.** The drop pod comes down in forest outside a Merczateer listening post. Jets fight overhead.
2. **Link-up.** The player meets two or three other Pathfinders.
3. **Picquets.** The squad works through the outer sentries in the trees.
4. **The post.** Yard, barracks, then a multi-storey signals block held by Merczateer 4.
5. **The find.** The signals room gives up the location of the jammer facility.
6. **Hold.** The squad holds the block against a counter-attack until extraction. End of map.

The map is built for vertical movement from the start: rooftops, ledges, open ceilings, gaps that need the double jump, and enemies placed above and below the player.

## 4. The player

**Movement**
- Run, crouch, jump.
- Slide (from a run into a crouch).
- Ledge climbing.
- Leaning left and right. The lean must not move the player's body off a ledge.
- Butt booster: one extra jump in the air, and a short dash in the direction of movement. Both recharge on a short timer.

**Weapons** (2007-era AN issue)

| Weapon | Role | Alternate fire |
| --- | --- | --- |
| MSP pistol | Sidearm, always carried | Fit or remove a suppressor: quieter, slightly weaker |
| MBR Classic, black furniture, with the BAK bayonet (not the BAK 04) | Main rifle | Bayonet thrust: a melee kill |
| M1897 trench gun | Close range | Slam fire: hold to fire as fast as the pump cycles, with a wider spread |
| AN-MG (a blockier SARGE) | Found once, near the end, for the hold | Brace: slower movement, much less recoil |

**Added by the owner, 2026-12-28 (for Plan 2):**
- **Trishot wrist shotgun:** the marine's emergency backup weapon, worn on the wrist. Always carried, fired on its own key without switching weapons.
- **Grenades:** the armory's Mk 5 Modular Grenade, ten payloads (HE frag, concussion, flash, IR smoke, flare, chaff, foam, EMP, plasma, nanite). The first five are built; see `docs/2026-12-28-plan-2-weapons.md`.
- **Ammunition is realistic:** real magazines; swapping one throws away its remaining rounds.

Every weapon reloads. The old reference HMAW (black and red) belongs to the period but is held for a later map.

## 5. What map one must prove

- Slide, ledge climbing, leaning, double jump, dash.
- Reloading, one alternate fire per weapon, a bayonet attack.
- Soldiers who use cover, throw grenades and call out to each other.
- Two or three squadmates who fight beside the player.
- Radio messages and a short briefing.
- Rooms over rooms, dynamic lights and shadows, breakable props.

Left for later: grav pack, jetpack, vehicles as enemies, bosses, upgrades, the HMAW, voice acting.

## 6. The Merczateers

Black equipment, a mix of Russian and western kit. Reference pictures are in `refs/merczateers`.

The owner has not named the troop types. They are numbered 1 to 6 after the reference pictures `refs/merczateers/merczateer_1.webp` to `merczateer_6.webp`; no type gets a name or a role unless the owner gives one. Earlier names in this section were Claude's own and are withdrawn.

| Number | What the owner has said |
| --- | --- |
| 1 | "special forces" (2026-12-28) |
| 2 | Nothing yet |
| 3 | Nothing yet |
| 4 | Nothing yet |
| 5 | Anthony Lehane, one of the two brothers who lead the Merczateers |
| 6 | The common rifleman: "yeah sure guess its the gasmask trooper" (2026-12-28) |

Roles in a fight (who takes cover, who flanks, who suppresses, who leads) are not assigned to numbers yet. That is for the owner to set before the soldiers are built.

**How they think.** Each soldier runs a small set of states: idle, alerted, move to cover, fire from cover, advance, flank, throw grenade, fall back. Cover points are markers placed in the map. A shared alert passes the player's last known position to soldiers nearby, with a shouted callout.

## 7. Squadmates

- Follow the player, move to cover points, and fire at visible enemies.
- When badly hit they go down, and get back up at the next checkpoint. The player cannot fail the map because of them.
- They never block doors or corridors: the player can push through them.

## 8. Story delivery

- One briefing screen before the map.
- Radio messages as on-screen text with a radio tone.
- Objectives shown on the heads-up display.

## 9. Look and sound

- **Sprites:** characters in eight directions, rendered from 3D models and reduced to pixels, at roughly twice classic Doom's resolution.
- **Models:** the AN side uses the ORIGINAL 2007 gear, not the current armory models. The owner is gathering the Mk1 models. Until they arrive, plain placeholder figures stand in so the gameplay work is not held up. No substitute models are built without asking.
- **Sprite method:** render every frame from the posed model. AI frame generation is kept only as a fallback for a subject with no model.
- **Places:** forest and a Soviet-style military post; brutalist concrete.
- **Sound:** original or freely licensed sounds only, each one listed with its source in a credits file.

## 10. Project layout

```
crucifix/
  docs/        design and plans
  refs/        reference pictures
  REFERENCES.md
  game/        everything that ships
    zscript/   player, weapons, enemies, squad, mission (one folder each)
    maps/      map files (UDMF text format)
    sprites/ sounds/ textures/
    mapinfo, gameinfo and other definition files
  tools/       build and check scripts
  build/       the packed game file (made by the build script)
```

Each code area has one job and talks to the others through a small surface:

| Area | Job | Depends on |
| --- | --- | --- |
| player | Movement, the booster, leaning | nothing |
| weapons | The four weapons, reloading, alternate fire | player |
| enemies | Soldier states, cover use, callouts, grenades | cover markers |
| squad | Squadmate behaviour, down and revive | cover markers |
| mission | Objectives, radio, checkpoints, the briefing | the map's scripted triggers |

## 11. Checking the work

- **Build check:** a script packs the game and starts the engine in a mode that loads the scripts and exits, so every change is checked for script errors without opening a window on the owner's screen.
- **Test map:** a small grey room with every mechanic laid out (a gap for the double jump, a ledge, cover points, one of each enemy), built before map one.
- **Play:** how it feels can only be judged by the owner. Each stage ends with a build for the owner to play.
- **Maps:** layouts can be written by script, but level flow needs a human eye in Ultimate Doom Builder. The owner walks each version and reports, or adjusts it directly.

## 12. Open items

- Pictures of Lurdan Huszar (owner).
- The Mk1 gear models (owner).
- The alternate fires for the MSP, trench gun and AN-MG are Claude's proposals; the owner may change them.
