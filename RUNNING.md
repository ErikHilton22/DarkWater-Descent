# Running The Project

This project now launches a popup scuba-horror game window by default.

## Requirements

1. Install Python `3.11+`.
2. Open a terminal in this folder:
3. `c:\Users\18015\Downloads\VibeCoding\final-project-u1335354`

## Start The Game

Run:

```powershell
python main.py
```

If `python` does not resolve on your machine, try the full launcher path or fix the Windows Python alias first.

## How To Play

- A popup window opens with a larger map, status panel, command log, and text entry box.
- The top of the window includes clickable controls for a map legend, a minimap button, and a restart button.
- Clicking `Legend` or `Map` a second time now closes that window instead of opening duplicates.
- Use the arrow keys for the main movement loop:
  `Left` = west, `Right` = east, `Up` = ascend, `Down` = descend.
- `WASD` also moves the diver in the same way.
- The diver always starts at `10m`.
- Each row of the map represents `10m` of depth.
- The full ocean map is much larger now, roughly `40 x 40`, while the popup shows a `12 x 12` viewport.
- The popup now protects that `12 x 12` gameplay view while resizing. The widgets reflow around it, and the window cannot be dragged smaller than the minimum functional size needed to keep the full map visible.
- The text box is still used for special actions like `enter cave`, `exit cave`, `use cave exit`, `take harpoon`, and `use harpoon`.
- Basic movement stays on the arrow keys and `WASD`, so the on-screen typed command list no longer includes `move west`, `move east`, `ascend`, `descend`, or `quit`.
- The text box is also used for inventory actions like `take spare tank`, `replace tank`, and `drop lantern`.
- `replace tank` appears in the visible dive-command options whenever you are carrying at least one spare tank.
- The diver starts with `10` lanterns, and `drop lantern` appears in the visible dive-command options while you still have lanterns available.
- The window no longer shows a live command log; instead, the game keeps an internal history that can be saved after the run ends.
- The game opens ready for movement immediately, so the command text box is not selected by default.
- The save-log button stays hidden until the dive ends by treasure, death, or resurfacing.
- The restart button immediately ends the current run and creates a fresh map with reset starting stats.
- Depth and oxygen now appear in separate stat boxes that fill the lower-right part of the window and refresh after each move.
- Lantern count now appears in its own stat box beside the other inventory widgets.
- Spare oxygen tanks can be collected and stored in inventory.
- Spare tanks are shown as a row of tank markers instead of a numeric count.
- Spare tanks are more common now, and each one secretly contains between `60%` and `100%` air.
- You do not know how full a spare tank is until you equip it with `replace tank`.
- Replacing a tank swaps in one spare tank. If you swap early, the remaining air in the old tank is lost.
- Harpoon ammo appears as its own stat box only after the harpoon has been found.
- Landing directly on a shark or barracuda no longer kills instantly. You can fire a harpoon for a `70%` kill chance, or try to flee with a `40%` escape chance.
- A successful harpoon kill against a shark or barracuda has a `25%` chance to immediately award two extra harpoon shots.
- If you escape a shark or barracuda successfully, you lose an extra `400 PSI` from the burst of effort.
- Kelp and coral are much more common in shallower water and become sparse below `50m`.
- Visibility is shown as a mouse-following reveal lens.
- The lens is a transparent curved `90` degree cone that reveals only the exact parts of tiles it currently passes over.
- The cone now reaches about `5` tiles at all depths.
- Distant tiles inside the cone are rendered much darker than nearby ones, so visibility fades out instead of staying equally bright across the full range.
- The diver now stays centered in the `12 x 12` view, and movement makes the map scroll around them instead of sliding the diver toward the edge of the screen.
- Dropped lanterns reveal a circular area about `6` blocks across, with the same kind of darkening gradient toward the edge of the light.
- Anything beyond the playable map now appears as dark gray blocked terrain on all sides.
- The minimap shows the path the diver has already taken in a compact grid, and it also marks dropped lanterns.
- A single cave mouth can appear on the ocean map. When you land on it, use `enter cave` to switch to the cave interior map.
- Inside the cave, you can backtrack with `exit cave` or find a hidden alternate route and use `use cave exit`.
- The map outside the cone stays hidden, and tiles at the cone edge can be only partially revealed.
- Every action spends oxygen and affects your dive state.
- Ascending too quickly when nitrogen is high can kill the diver with the bends.
- Finding the lost treasure chest ends the game with a win.

## Fallback

- If the popup window fails to open, the game falls back to a plain terminal version automatically.

## Reference

- Player command list: `DIVER_OPTIONS.md`
- The game logic is kept separate from the UI so we can keep iterating on the themed window without rewriting the rules.
