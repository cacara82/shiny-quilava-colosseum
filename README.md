# Shadow Quilava shiny hunt (Pokémon Colosseum, Dolphin)

A Python script (plus the screenshots it relies on) that I used to automate the shiny hunt for the Shadow Quilava in *Pokémon Colosseum* on the Dolphin emulator (Windows).

&nbsp;

<div align="center">
  <img alt="github-badge" src="https://img.shields.io/badge/github-repo-blue?logo=github">
  <img alt="lang-badge" src="https://img.shields.io/badge/lang-en | es-green">
  <img alt="license-badge" src="https://img.shields.io/badge/license-MIT-yellow">
  <img alt="python-badge" src="https://img.shields.io/badge/python-3.15-blue?logo=python">
</div>

&nbsp;

## General info

Colosseum has no wild encounters: the only Pokémon you can catch (called "snag" in-game) are Shadow Pokémon owned by trainers, so the only 'legit' way to shiny hunt is soft resetting before the battle.

Unlike *XD: Gale of Darkness*, snagged Shadow Pokémon in Colosseum **can** be shiny, thanks to a well-known bug. A Shadow Pokémon is never shiny while their original trainer owns it, but its data gets regenerated when you snag it, and that's when it can turn shiny. If you want to know more about shinies in these games, you can check the following article: [https://buriedrelic.neocities.org/pages/shadow_guide](https://buriedrelic.neocities.org/pages/shadow_guide).

Starting from the save PC, `shiny_quilava.py` walks to the trainer in Snagem Hideout (post-game), starts the battle and snags Quilava with a Master Ball. If you only have one Pokémon in your party, your trainer sends it out right away thanks to double battles and the script checks the color of its portrait. If it's not shiny it resets and if it is, it stops.

You can see some comparisons on the portraits of Quilava (regular vs shiny):

&nbsp;

<div align="center">
    <img alt="normal-icon" src="quilava-icon.png">
    <img alt="shiny-icon" src="quilava-shiny-icon.png">
</div>

&nbsp;

## Requirements

```
py -m pip install pillow
```

Everything else is in Python's standard library.

## Tested setup

- Pokémon Colosseum, Spanish PAL version (GC6P01), at Dolphin's native 25 fps
- Dolphin 2606a (JIT64 SC, Direct3D 11), maximized window (not fullscreen)
- Windows 11, 1920x1080 screen
- Party: just one Pokémon (Espeon), with a Master Ball in the bag

Screen detection is based on reference images from this exact setup (see `references/`). A different language, resolution or window layout means new references and coordinates.

## Hotkeys & usage

Run it from CMD or PowerShell in the script folder. Every mode gives you 5 seconds to click on the Dolphin window. **Hold F12 to stop at any time.**

| Key | Action |
|---|---|
| X | A button |
| Arrow keys | Movement |
| Tab | Turbo (disable speed limit), held down |
| Del | Reset |

```
py shiny_quilava.py              # full hunt
py shiny_quilava.py route        # route only (start right after loading the save)
py shiny_quilava.py route 3      # route from step 3
py shiny_quilava.py search       # trainer search + battle (start at the end of the route)
py shiny_quilava.py menu         # Master Ball menu sequence (start on the FIGHT menu)
py shiny_quilava.py detect       # live view of what the script detects on screen
py shiny_quilava.py test         # classifies the portrait currently on screen
py shiny_quilava.py calibrate    # set the portrait zone with the mouse and F9
py shiny_quilava.py capture      # F9 saves a full screenshot
py shiny_quilava.py pixel        # position and color under the mouse
```

The script sends keystrokes to whatever window has focus, so you can't use the PC while it's hunting.

All the tunable values are at the top of `shiny_quilava.py`, so feel free to tweak them until they work for your setup.

## Notes

- Back up your memory card before running it, just in case.
- If Dolphin runs as administrator, your terminal has to as well.
- The script only uses the masks in `references/`. The full screenshots in `context-screenshots/` are where those masks came from, and the icons in the root are just for context purposes.
