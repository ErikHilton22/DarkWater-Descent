# Scuba Diver Options

These are the commands available in the current prototype.

- Arrow keys and `WASD` handle the main movement loop in the popup window.
- `scan`
- `enter cave`
- `exit cave`
- `use cave exit`
- `take spare tank`
- `replace tank`
- `drop lantern`
- `take harpoon`
- `use harpoon`
- `take treasure`
- `help`

Notes:
- The exact list shown in-game changes based on your situation and inventory.
- The diver starts at `10m`.
- Each map row represents `10m` of depth.
- Visibility is a mouse-following `90` degree cone with a curved edge that acts like a reveal lens.
- The cone is transparent, only shows what it is currently covering, and can reveal only part of a tile when it glances across it.
- The cone projects roughly `5` tiles at all depths.
- Tiles near the far edge of the cone appear much darker than tiles close to the diver.
- The main view is a `12 x 12` scrolling window over a much larger map, and the diver stays centered while the map shifts around them as you move.
- The popup layout resizes around that fixed `12 x 12` view, and the window has a minimum size so the map never gets clipped by the surrounding UI.
- Anything beyond the playable map appears as dark gray blocked terrain.
- The typed command list now focuses on special actions. Basic movement stays on the arrow keys and `WASD` instead of being listed as text commands in the popup.
- `replace tank` appears in the visible dive-command list whenever you have at least one spare tank in inventory.
- `drop lantern` appears in the visible dive-command list while you still have lanterns left and there is not already a lantern on your current tile.
- Use the minimap button to review the trail of visited tiles in a compact overview.
- The minimap also marks dropped lanterns, and the `Map` and `Legend` buttons now toggle their windows instead of opening duplicates.
- Use the restart button to abandon the current run and immediately begin a new map with reset stats.
- The current depth and oxygen are shown in separate stat boxes in the lower-right of the window.
- Spare tanks are stored in inventory and shown in their own stat box.
- Lanterns are stored in inventory, start at `10`, and appear in their own stat box.
- Spare tanks are displayed as tank icons rather than a number.
- Dropped lanterns light a circular area about `6` blocks wide, and the light still fades toward the outer edge.
- Spare tanks are more common, and each one holds a hidden amount of air between `60%` and `100%`.
- Replacing a tank equips one spare tank, reveals its actual air amount, and throws away any air left in the old tank.
- Harpoon ammo is hidden until the harpoon is actually found, then it appears in its own stat box.
- If you land on a shark or barracuda tile, `use harpoon` becomes a high-risk point-blank shot with a `70%` kill chance.
- Killing a shark or barracuda with that point-blank harpoon shot has a `25%` chance to award two extra harpoon shots immediately.
- Trying to move away from a shark or barracuda gives you a `40%` chance to escape, and a successful escape burns an extra `400 PSI`.
- After the dive ends by victory or failure, a small save button appears below `Submit` so you can export the command log.
- `ascend 20` jumps two rows upward and is risky when nitrogen is high.
- `enter cave` only appears when you are standing on the cave mouth in the ocean map.
- `exit cave` returns you the way you came, while `use cave exit` takes you to a different place in the ocean.
- `take harpoon` only appears when you are standing on the harpoon gun tile.
