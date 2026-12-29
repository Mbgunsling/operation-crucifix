# Operation Crucifix art (made in the holster chat, by the owner's order of 2026-12-28)

Rules from the owner: real pixel art, drawn at sprite size, never shrunken renders; NOT stylised, NOT toony. `rejected/` holds the shrunken batch: do not use it.
Drawn so far (front view only): Merczateers 1 to 6, `tools/merc1.py` to `merc6.py`, `drawn/merc1_front.png` to `merc6_front.png`, sheet `sheets/all_six.png`; verdict pending.
NUMBERS ONLY (owner, 2026-12-28): the six are 1, 2, 3, 4, 5, 6 in the order of refs/merczateers/01 to 06. The owner has not given permission for any other names; do not invent any.
LOOK APPROVED by the owner 2026-12-28 on `drawn/merc1_front.png` (`tools/merc1.py`). The full-helmet figure (refs/merczateers/01) is SPECIAL FORCES, not a rifleman (owner's correction). The common rifleman is the gas-mask trooper, CXRF (owner, 2026-12-28).

## Agreed with the code chat (local_e39e00f9-4184-4372-8529-45f3087a728d)
- That chat leaves `art/` alone; nothing from here goes into `game/` until names, sizes and offsets are sent to it, so gen_assets.py can skip those files.
- Soldiers: eight rotations, about 110 px tall, Scale 0.5, feet on the bottom edge. CXSF special forces, full helmet (was CXRF), CXRF gas-mask trooper = the common rifleman (was CXGM), CXOF officer, CXNV night-vision commando, CXHG heavy gunner, CXSQ squadmate. We choose the frame letters.
- First-person weapons: A rest, B firing, C lowered for reload, D thrust; CXMS MSP, CXMB MBR Classic, CXSG M1897, CXMG AN-MG; 120x110 px, grAb offset (-180, -58) on a 320x200 screen.
- CXTG A-C target. CXPK A-F: MSP mag, MBR mag, 12 gauge, MG drum, .410, AN-MG. CXGR A-H: frag, concussion/EMP, flash, IR smoke, flare, chaff, foam, plasma. CXPF puff, CXEX explosion, CXSM smoke, CXCH chaff, CXFL flare, CXPL plasma fire, CXFM foam orb, CXRP rope dot.
- Graphics CXARROW, CXCROSS. Textures CXWALL, CXFLOOR, CXLEDGE, CXCEIL. True-colour PNGs are fine.
- Not designed yet: wrist shotgun view, grenade throw hand, HUD, title screen, program icon.

**CANCELLED by the owner, 2026-12-28.** No more art is being made here. The six fronts were not accepted and nothing went into the game.

## Change of direction, 2026-12-28 (owner)
The drawn figures were "a bit on the stylized side". Soldier sprites are now built from the owner's character renders (crucifix/tools/cutout.py). This replaces the rule above against shrunken renders.
