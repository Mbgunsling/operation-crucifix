# Reference mods and games

Gathered 2026-12-28. "Reuse" says what the search found about using the code or art. Anything not marked as checked must be confirmed in the project's own licence file before a line is copied.

Result of the checks: only ZMovement has a clear, permissive statement. Everything else is study-only. Decision (owner, 2026-12-28): own code, with small permitted libraries.

| Project | What to study | Reuse |
| --- | --- | --- |
| **Selaco** (commercial, modified GZDoom) | Squad AI with callouts, destructible and reactive scenery, lighting, slide and dash, level detail | Closed. Study by playing only. |
| **Wolfenstein: Blade of Agony** (free standalone, GZDoom) | The closest match in kind: a human-army war campaign with friendly soldiers, tanks, aircraft overhead, briefings, cutscenes and a compass/objective system | Source is public, but the repository states the material may not be used in other projects without the team's permission. Study only, or ask them. |
| **Ashes 2063 / Afterglow** (free total conversion) | Reload system, human enemies, rooms over rooms, destructible terrain, portals, a rideable motorcycle (reference for enemy dirtbikes) | Searched 2026-12-28: no published reuse terms found. Study only unless the author agrees. |
| **Blackout** (2026, alpha, UZDoom 5.0+) | Slow tactical clearing, cover, suppression, noise drawing attention: the Pathfinder episode | Searched 2026-12-28: alpha by PKmX, no reuse terms published. Study only. |
| **BREACH** (UZDoom/GZDoom total conversion) | Close-quarters tactical play, weapon sights, night-vision shader, 3D animated weapon models | Searched 2026-12-28: no reuse terms found. Study only. |
| **Hideous Destructor** | Deep weapon handling, wounds, squad-style human enemies; a ceiling for realism, not a target | Searched 2026-12-28: source is on Codeberg (mc776); licence file not confirmed. Study only. |
| **Project Brutality** (public on GitHub) | Weapon feel, alternate fires, ledge climbing, effects | Checked 2026-12-28: the repository has NO licence file. Its README asks for permission where possible and credit always; art comes from many authors (DetailedCredits.txt). Study only. |
| **Brutal Doom** | Weapon feel only. Its gore and finishers are NOT wanted (owner, 2026-12-28) | Do not copy. |
| **ZMovement** (movement library) | Dash, crouch-slide, air control | Author's statement: credit required, no permission needed. Confirm in the download. |
| **Nashmove and its ledge-climbing variant** | Movement base and ledge climbing | Searched 2026-12-28: only third-party copies found on GitHub, the original's terms not confirmed. Check Nash's own release before use. |
| **Tactical Lean add-on** (Josh771) | Leaning; known flaw: the lean is a sidestep, so you can fall off ledges | Searched 2026-12-28: no terms found. Write our own (and fix the flaw). |
| **Flankers** (ZDoom forum) | Enemies picking flanking positions 90 degrees to the player's side | Searched 2026-12-28: no terms found in the thread summary. Idea only; write our own. |

## Sources

- https://github.com/Realm667/WolfenDoom
- https://boa.realm667.com/help/docs
- https://doomwiki.org/wiki/Ashes_2063
- https://www.pcgamer.com/games/fps/this-mod-transforms-doom-into-a-terrifying-tactical-shooter-and-its-partly-inspired-by-another-pc-gaming-classic/
- https://www.moddb.com/mods/doom-blackout
- https://www.moddb.com/mods/breach2
- https://doomwiki.org/wiki/Hideous_Destructor
- https://doomwiki.org/wiki/Project_Brutality
- https://aur.archlinux.org/pkgbase/project-brutality-git
- https://forum.zdoom.org/viewtopic.php?p=1116689 (ZMovement)
- https://www.doomworld.com/forum/post/1996209 (ZMovement credit statement)
- https://www.moddb.com/downloads/tactical-lean-addon
- https://forum.zdoom.org/viewtopic.php?p=1208045 (Flankers)

## Studied for behaviour

- 2026-12-28: Blade of Agony, `scripts/actors/enemies/base.zs` (soldier chase, dodge, hide and grenade reactions). Read to understand the behaviour; no code copied. Ideas taken: sidestep under the player's aim, crouch behind any low barrier, flee grenades.
