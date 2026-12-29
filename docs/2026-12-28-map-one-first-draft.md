# Map one, first draft (E1M1 "The Landing")

Built by Claude on its own initiative, 2026-12-28, under the owner's clearance: "i'm giving you clearance to start cooking on your own a little, making art assets, building levels, designing mechanics, enemies etc". It follows the approved design in `2026-12-28-map-one-design.md`. Everything marked PROPOSAL is Claude's invention and the owner's to change.

## How it is made

- `tools/levelkit.py`: a level builder. Rectangles of sectors are painted on a 32-unit grid and written as a UDMF map. Rooms over rooms use the engine's 3D floors ("slabs").
- `tools/make_e1m1.py`: the map itself, as a readable script. Run it to regenerate `game/maps/E1M1.wad`.
- `game/zscript/mission/cx_mission.zs`: objectives, radio, checkpoints, counter-attack waves, and map one's stages.
- `game/zscript/squad/cx_marine.zs`: the squadmates.

## The route, west to east

1. **Landing clearing.** The drop pod in its crater.
2. **Forest track and link-up.** Two Pathfinders wait; they join when the player reaches them.
3. **Picquet woods.** Seven riflemen in two groups either side of a gully (160 wide, 96 deep: a double jump clears it, or walk round the south end), one on a watch platform. They face away from the track and see 1000 units at night, so the player chooses when it starts.
4. **The post.** A wall with one gate. Yard with crates, a truck and lamps; a one-storey barracks with a roof you can stand on; the signals block with two storeys, stairs inside, and a roof.
5. **The find.** Use the console on the upper floor of the signals block (F).
6. **The hold.** Three waves of five riflemen come in from the gate and the yard edges. An AN-MG is on the roof. When they are dead, go to the roof.

## Mission stages

| Stage | Objective shown | Ends when |
| --- | --- | --- |
| 0 | Link up with your team | Player reaches the link-up |
| 1 | Clear the picquets in the woods | All picquets dead (checkpoint), or the player reaches the gate |
| 2 | Break into the listening post | Player reaches the gate |
| 3 | Reach the signals room, upper floor | Console used (checkpoint) |
| 4 | Hold the signals block | Three waves dead (checkpoint) |
| 5 | Get to the roof for extraction | Player on the roof; "MISSION COMPLETE", then the map ends |

A checkpoint gets downed squadmates back on their feet. It does not save the game yet.

## Squadmates

- Wait until the link-up, then follow. They fire only at soldiers who are already alerted.
- 150 health. When that runs out they go down and get up at the next checkpoint.
- The player walks through them. The player's fire and theirs do not hurt each other.
- Left behind by a jump or climb for 3 seconds, they catch up to a spot behind the player.

## PROPOSALS (Claude's, not the owner's)

- **Merczateer 4 as a heavy gunner:** 170 health, slow, 9-round bursts from a 100-round belt, no grenades, amber visor on the placeholder. One holds the signals room, as the approved outline says "held by Merczateer 4".
- **Radio lines and the callsigns** COMMAND, PATHFINDER and RAZOR "two-one".
- **Soldiers do not hurt or turn on each other.** Without this they shot each other in the back and started fighting among themselves.
- **Night sight limit** of 1000 units and a 150 degree arc for soldiers who have not been alerted.
- **Breakable wooden crates**, yard lamps with light, the antenna mast, placeholder night sky, grass, dirt, rock, concrete, plank and steel textures.

## Proven in the hidden walkthrough

The whole mission from landing to "MISSION COMPLETE"; every objective change; squad joining, following and catching up; soldiers standing on the upper floor (5 of 23 start above ground); the player standing at 144 on the upper floor and 288 on the roof; all three waves arriving; no monster stuck in a wall; nothing placed outside the map; a yard fight in which the soldiers hit the player and the squad.

## Not proven, or not done

- Nobody has walked it. Stairs, door widths, jump distances, sight lines and difficulty are untested by a person.
- What the screen shows after the map ends (it returns to the title).
- No briefing screen, no jets overhead, no saving at checkpoints, no shadows beyond the engine's own lighting.
- Soldiers cannot use the stairs on purpose; those upstairs stay upstairs.
- Squadmates do not use cover.
