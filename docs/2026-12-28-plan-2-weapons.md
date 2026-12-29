# Operation Crucifix, Plan 2: Weapons

**Goal:** the Pathfinder's weapons, grenades and wrist shotgun, playable against practice targets in the test room, with placeholder pictures and sounds.

**Status (2026-12-28):** built; passes `python tools/check.py`; waiting for the owner's first play test. The code is in the repository, so it is not repeated here. All numbers are in `docs/TUNING.md`.

## Decisions from the owner (2026-12-28)

- **Ammunition:** realistic. Rounds in the weapon are counted separately from spare magazines; swapping a magazine throws away what was left in the old one. Pickups are whole magazines.
- **Trishot wrist shotgun:** three .410 shells, one per pull, on its own key. It fires even while the weapon in hand is reloading. Pulling it empty starts its reload.
- **Grenades:** the armory's Mk 5 Modular Grenade. Its ten payloads are HE frag, concussion, flash, IR smoke, flare, chaff, foam, EMP, plasma and nanite.
- **Art:** plain placeholder shapes until real art is made.

## What was built

| Piece | File | Notes |
| --- | --- | --- |
| Weapon base, MSP, MBR Classic, M1897, AN-MG | `game/zscript/weapons/cx_weapon.zs` | Reload on R; alternate fire on the right mouse button |
| Magazines and shells | `game/zscript/weapons/cx_ammo.zs` | |
| Grenades: five payloads | `game/zscript/weapons/cx_grenades.zs` | Bounce, 3 second fuse |
| Grenade throw and wrist shotgun | `game/zscript/player/cx_pathfinder.zs` | |
| Text display and key events | `game/zscript/ui/cx_hud.zs` | Health, weapon and rounds, grenade type, wrist shells, a crosshair |
| Practice target, bullet impact | `game/zscript/world/cx_props.zs` | Target falls at 100 damage and stands back up |
| Placeholder pictures and sounds | `tools/gen_assets.py` | Generated; nothing from Doom |
| Test room items | `tools/make_testmap.py` | Three targets, every ammunition type, the AN-MG, all five grenades |

## Claude's own choices, for the owner to confirm or change

- **Five of the ten grenade payloads** are built: HE frag, concussion, flash, IR smoke, flare. Chaff, foam, EMP, plasma and nanite wait until the owner says what each does in a fight.
- **Flash and smoke do nothing to soldiers yet**, because there are no soldiers. The flash whites out the player's own view; the smoke is a cloud. Their effect on the enemy is part of Plan 3.
- **Carried at the start:** MBR Classic, MSP, M1897, with 4 rifle magazines, 3 pistol magazines, 15 shotgun shells, 6 wrist shells, 2 frag, 1 flash, 1 smoke. The AN-MG is a pickup. Syxx's notes propose a much lighter start (see `docs/SYXX_NOTES.md`); this is easy to change.
- **Keys:** G throw, H next grenade type, V wrist shotgun.
- **The HMAW** is still held for a later map.

## Play test checklist

1. Each weapon fires, shows its rounds going down, and clicks when empty.
2. R reloads; the spare count drops by one magazine (one shell at a time on the M1897, and firing interrupts it).
3. Reloading a half-full rifle loses the rest of that magazine.
4. Right mouse: MSP suppressor on and off (quieter sound), MBR bayonet thrust knocks a close target down, M1897 slam fire, AN-MG brace (slow walk, tight fire).
5. Targets flash when hit, fall at 100 damage and stand back up.
6. Walking over the boxes by the start picks them up.
7. G throws the selected grenade; H changes type. Frag damages targets, concussion pushes you, flash whites out your view, smoke makes a cloud, flare lights the area.
8. V fires the wrist shotgun three times, then reloads on the fourth pull; it fires during a rifle reload.
9. The weapon pictures sit at the bottom right of the screen. If they are misplaced, say where they appear.

## Changes after the owner's first play test (2026-12-28)

Owner's notes: targets did not flash; the text was unreadable; the crosshair was not aligned; grenade payloads defined; keys changed.

- **Targets** now light up white for 8 tics on every hit, with a sound (the hit reaction is forced in code, not left to chance).
- **Display:** double-size text on dark panels; the crosshair is a picture centred on the screen, not a text character.
- **Grenades, eight payloads:** HE frag, concussion with EMP, flash, IR smoke, flare, chaff, foam, plasma. Nanite is not used in this game.
  - Chaff: a cloud like IR smoke; it stops enemy homing weapons locking on (for the ABATS in episodes 2 and 3). The lock-breaking part is built when something fires homing weapons.
  - Foam: seven solid orbs of construction foam as a barrier, obstacle or step; each orb can be shot out (60 health).
  - EMP: part of the concussion grenade. Disabling electronics is built when there are electronics (turrets, vehicles, lights).
  - Plasma: the napalm grenade, cyan fire, eleven patches burning for about 8 seconds.
- **Keys:** C melee (every weapon; the rifle thrusts its bayonet), F wrist shotgun, G throw, Shift+G next grenade type, V use. The MBR's right mouse button is now free.
- **F doubles as use (owner, 2026-12-28):** facing something usable within 64 units, F uses it and does not fire. A red box by the start turns green when used, to test this.
