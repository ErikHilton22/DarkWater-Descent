from __future__ import annotations

from dataclasses import dataclass, field
import math
import random
from typing import Dict, Iterable, List, Optional, Set, Tuple


Coord = Tuple[int, int]


@dataclass
class Cell:
    biome: str
    traversable: bool = True
    feature: Optional[str] = None
    visited: bool = False


@dataclass
class Area:
    name: str
    width: int
    height: int
    grid: List[List[Cell]]
    meters_per_row: int
    kind: str

    def cell_at(self, pos: Coord) -> Cell:
        x, y = pos
        return self.grid[y][x]


@dataclass
class Player:
    position: Coord
    oxygen_psi: int = 2200
    lanterns: int = 10
    spare_tanks: List[int] = field(default_factory=list)
    nitrogen: int = 10
    has_harpoon: bool = False
    harpoon_ammo: int = 0
    inked_turns: int = 0
    alive: bool = True
    current_area: str = "ocean"


@dataclass
class TurnResult:
    message: str
    game_over: bool = False
    victory: bool = False


@dataclass
class DiveGame:
    width: int = 40
    height: int = 40
    seed: Optional[int] = None
    meters_per_row: int = 10
    start_row: int = 0
    sky_rows: int = 0
    rng: random.Random = field(init=False)
    player: Player = field(init=False)
    areas: Dict[str, Area] = field(init=False, default_factory=dict)
    current_message: str = field(init=False, default="")
    victory: bool = field(init=False, default=False)
    turn_count: int = field(init=False, default=0)
    nearby_text: str = field(init=False, default="Only the creak of your tank follows you.")
    tank_capacity: int = field(init=False, default=2200)
    harpoon_pos: Coord = field(init=False)
    oxygen_tank_positions: List[Coord] = field(init=False, default_factory=list)
    shark_pos: Coord = field(init=False)
    barracuda_pos: Coord = field(init=False)
    octopus_pos: Coord = field(init=False)
    treasure_pos: Coord = field(init=False)
    cave_entrance_pos: Coord = field(init=False)
    cave_return_pos: Coord = field(init=False)
    cave_hidden_exit_pos: Coord = field(init=False)
    cave_exit_ocean_pos: Coord = field(init=False)
    lantern_positions: Dict[str, Set[Coord]] = field(init=False, default_factory=dict)

    def __post_init__(self) -> None:
        self.rng = random.Random(self.seed)
        self._build_world()

    @property
    def current_area(self) -> Area:
        return self.areas[self.player.current_area]

    @property
    def depth(self) -> int:
        if self.player.current_area != "ocean":
            return (self.player.position[1] + 1) * self.current_area.meters_per_row
        return max(10, (self.player.position[1] + 1) * self.current_area.meters_per_row)

    def _build_world(self) -> None:
        ocean_grid = [[Cell(biome="open") for _ in range(self.width)] for _ in range(self.height)]
        ocean = Area(
            name="Open Ocean",
            width=self.width,
            height=self.height,
            grid=ocean_grid,
            meters_per_row=self.meters_per_row,
            kind="ocean",
        )
        self.areas["ocean"] = ocean

        cave_width = 16
        cave_height = 16
        cave_grid = [[Cell(biome="cave") for _ in range(cave_width)] for _ in range(cave_height)]
        cave = Area(
            name="Sunken Cave",
            width=cave_width,
            height=cave_height,
            grid=cave_grid,
            meters_per_row=5,
            kind="cave",
        )
        self.areas["cave"] = cave
        self.lantern_positions = {"ocean": set(), "cave": set()}

        start = (1, self.start_row)
        self.player = Player(position=start)

        self._populate_ocean(ocean, start)
        self._populate_cave(cave)

        ocean.cell_at(start).visited = True
        self._reveal_nearby()
        self.nearby_text = self.describe_nearby()
        self._refresh_message(
            "You enter the water at 10m, with deep blue waiting below."
        )

    def _populate_ocean(self, ocean: Area, start: Coord) -> None:
        for y in range(ocean.height):
            for x in range(ocean.width):
                pos = (x, y)
                cell = ocean.cell_at(pos)

                depth_band = y / max(1, ocean.height - 1)
                roll = self.rng.random()
                depth_here = max(10, (y + 1) * self.meters_per_row)
                kelp_chance = 0.1
                if depth_here >= 50:
                    kelp_chance = 0.035
                if depth_here >= 90:
                    kelp_chance = 0.012
                if depth_band < 0.7 and roll < kelp_chance:
                    cell.biome = "kelp"
                else:
                    cell.biome = "open"

                if self.rng.random() < 0.09 and pos != start and x not in {0, ocean.width - 1}:
                    cell.feature = "rock"
                    cell.traversable = False

        reef_clusters = max(10, ocean.width // 4)
        cluster_offsets = ((0, 0), (1, 0), (-1, 0), (0, 1), (1, 1), (-1, 1), (0, -1))
        for _ in range(reef_clusters):
            seed_x = self.rng.randint(1, ocean.width - 2)
            max_reef_row = min(ocean.height - 1, self.sky_rows + 4)
            seed_y = self.rng.randint(self.sky_rows, max_reef_row)
            for dx, dy in cluster_offsets:
                rx = seed_x + dx
                ry = seed_y + dy
                if 0 <= rx < ocean.width and 0 <= ry < ocean.height:
                    reef_cell = ocean.cell_at((rx, ry))
                    if reef_cell.traversable:
                        reef_cell.biome = "reef"

        self.cave_entrance_pos = (ocean.width - 5, ocean.height - 5)
        entrance_cell = ocean.cell_at(self.cave_entrance_pos)
        entrance_cell.biome = "open"
        entrance_cell.traversable = True
        entrance_cell.feature = "cave_entrance"

        self.harpoon_pos = self._pick_near(ocean, start, 3, forbidden={self.cave_entrance_pos})
        ocean.cell_at(self.harpoon_pos).feature = "harpoon"

        tank_forbidden = {start, self.harpoon_pos, self.cave_entrance_pos}
        self.oxygen_tank_positions = []
        for _ in range(6):
            tank_pos = self._pick_any(ocean, forbidden=tank_forbidden, min_row=self.sky_rows)
            self.oxygen_tank_positions.append(tank_pos)
            ocean.cell_at(tank_pos).feature = "oxygen_tank"
            tank_forbidden.add(tank_pos)

        self.octopus_pos = self._pick_any(ocean, forbidden=tank_forbidden, min_row=3)
        ocean.cell_at(self.octopus_pos).feature = "octopus"

        self.shark_pos = self._pick_any(
            ocean,
            forbidden={start, self.harpoon_pos, self.octopus_pos, self.cave_entrance_pos},
            min_row=2,
        )
        ocean.cell_at(self.shark_pos).feature = "shark"

        self.barracuda_pos = self._pick_any(
            ocean,
            forbidden={start, self.harpoon_pos, self.octopus_pos, self.shark_pos, self.cave_entrance_pos},
            min_row=2,
        )
        ocean.cell_at(self.barracuda_pos).feature = "barracuda"

        self.cave_exit_ocean_pos = self._pick_any(
            ocean,
            forbidden={
                start,
                self.harpoon_pos,
                self.octopus_pos,
                self.shark_pos,
                self.barracuda_pos,
                self.cave_entrance_pos,
            },
            min_row=1,
        )
        ocean.cell_at(self.cave_exit_ocean_pos).feature = "cave_exit_current"

    def _populate_cave(self, cave: Area) -> None:
        for y in range(cave.height):
            for x in range(cave.width):
                cell = cave.cell_at((x, y))
                cell.biome = "cave"
                if x in {0, cave.width - 1} or y in {0, cave.height - 1}:
                    if self.rng.random() < 0.45:
                        cell.feature = "rock"
                        cell.traversable = False

        mid_y = cave.height // 2
        treasure_y = min(cave.height - 2, mid_y + 1)

        path_cells = {(x, mid_y) for x in range(cave.width)}
        path_cells.update(
            {
                (cave.width - 4, treasure_y),
                (cave.width - 3, treasure_y),
                (cave.width - 3, mid_y),
            }
        )
        for pos in path_cells:
            cell = cave.cell_at(pos)
            cell.traversable = True
            cell.feature = None

        self.cave_return_pos = (0, mid_y)
        self.cave_hidden_exit_pos = (cave.width - 1, mid_y)
        treasure_candidates = sorted(
            pos for pos in path_cells if pos not in {self.cave_return_pos, self.cave_hidden_exit_pos}
        )
        self.treasure_pos = self.rng.choice(treasure_candidates)

        cave.cell_at(self.cave_return_pos).feature = "cave_return"
        cave.cell_at(self.cave_hidden_exit_pos).feature = "cave_exit"
        cave.cell_at(self.treasure_pos).feature = "treasure"

    def _pick_near(self, area: Area, origin: Coord, max_distance: int, forbidden: Iterable[Coord]) -> Coord:
        blocked = set(forbidden)
        candidates = [
            (x, y)
            for y in range(area.height)
            for x in range(area.width)
            if abs(x - origin[0]) + abs(y - origin[1]) <= max_distance
            and (x, y) not in blocked
            and area.cell_at((x, y)).traversable
        ]
        return self.rng.choice(candidates)

    def _pick_any(self, area: Area, forbidden: Iterable[Coord], min_row: int = 0) -> Coord:
        blocked = set(forbidden)
        candidates = [
            (x, y)
            for y in range(min_row, area.height)
            for x in range(area.width)
            if (x, y) not in blocked and area.cell_at((x, y)).traversable
        ]
        return self.rng.choice(candidates)

    def cell_at(self, pos: Coord, area_name: Optional[str] = None) -> Cell:
        area = self.areas[area_name] if area_name else self.current_area
        return area.cell_at(pos)

    def _reveal_nearby(self) -> None:
        self.current_area.cell_at(self.player.position).visited = True

    def visibility_radius(self) -> int:
        if self.player.inked_turns > 0:
            return 2
        return 5

    def lantern_radius(self) -> float:
        return 5.0

    def light_sources(self) -> List[Coord]:
        sources = [self.player.position]
        sources.extend(sorted(self.lantern_positions.get(self.player.current_area, set())))
        return sources

    def visibility_angle(self) -> float:
        if self.depth > 100:
            return 90.0
        return 120.0

    def visibility_label(self) -> str:
        return "limited"

    def is_visible(self, pos: Coord) -> bool:
        px, py = self.player.position
        if math.hypot(pos[0] - px, pos[1] - py) <= self.visibility_radius():
            return True
        for lx, ly in self.lantern_positions.get(self.player.current_area, set()):
            if math.hypot(pos[0] - lx, pos[1] - ly) <= self.lantern_radius():
                return True
        return False

    def describe_nearby(self) -> str:
        cell = self.cell_at(self.player.position)
        descriptions: List[str] = []

        if self.player.current_area == "ocean":
            px, py = self.player.position
            for name, pos in (
                ("a shark shadows your depth", self.shark_pos),
                ("a barracuda flickers across your lamp beam", self.barracuda_pos),
                ("an octopus clings to the rocks ahead", self.octopus_pos),
            ):
                target = self.cell_at(pos, "ocean")
                if target.feature is None:
                    continue
                distance = abs(pos[0] - px) + abs(pos[1] - py)
                if distance <= 2:
                    descriptions.append(name)

            if cell.feature == "cave_entrance":
                descriptions.append("a dark cave mouth opens in the reef wall")

            if cell.biome == "reef":
                descriptions.append("coral shelves glow in your light")
            elif cell.biome == "kelp":
                descriptions.append("kelp streams upward in the current")
        else:
            if cell.feature == "cave_return":
                descriptions.append("the route back to the open ocean is behind you")
            elif cell.feature == "cave_exit":
                descriptions.append("a pressure crack suggests another way out")
            elif cell.feature == "treasure":
                descriptions.append("something metallic glints beneath cave dust")
            descriptions.append("the cave walls press close around you")

        if not descriptions:
            return "Only the slow pressure of deep water presses around you."
        return ", ".join(descriptions[:2]).capitalize() + "."

    def status_line(self) -> str:
        weapon = ""
        if self.player.has_harpoon:
            weapon = f", harpoon ammo {self.player.harpoon_ammo}"
        return (
            f"{self.current_area.name} | depth {self.depth}m | visibility {self.visibility_label()} | "
            f"oxygen {self.player.oxygen_psi} PSI | nitrogen {self.player.nitrogen}{weapon}"
        )

    def stats_summary(self) -> List[str]:
        ammo = str(self.player.harpoon_ammo) if self.player.has_harpoon else "not found"
        return [
            f"Area: {self.current_area.name}",
            f"Depth: {self.depth}m",
            f"Oxygen: {self.player.oxygen_psi} PSI",
            f"Nitrogen: {self.player.nitrogen}",
            f"Harpoon ammo: {ammo}",
        ]

    def legend_items(self) -> List[Tuple[str, str]]:
        return [
            ("Diver", "Your current position."),
            ("Lantern", "A dropped lantern that lights the surrounding water."),
            ("Rock", "Blocked terrain."),
            ("Harpoon", "Weapon pickup with limited ammo."),
            ("Oxygen Tank", "A spare tank that goes into your inventory."),
            ("Threat", "Known shark, barracuda, or octopus tile."),
            ("Treasure", "The lost chest once revealed."),
            ("Cave Mouth", "Ocean entrance to the cave map."),
            ("Cave Exit", "A cave exit that returns you to the ocean elsewhere."),
        ]

    def options(self) -> List[str]:
        commands: List[str] = []
        if self.player.current_area == "ocean" and self.cell_at(self.player.position).feature == "cave_entrance":
            commands.append("enter cave")
        if self.player.current_area == "cave" and self.cell_at(self.player.position).feature == "cave_return":
            commands.append("exit cave")
        if self.player.current_area == "cave" and self.cell_at(self.player.position).feature == "cave_exit":
            commands.append("use cave exit")
        if self.cell_at(self.player.position).feature == "harpoon":
            commands.append("take harpoon")
        if self.cell_at(self.player.position).feature == "oxygen_tank":
            commands.append("take spare tank")
        if self.player.spare_tanks:
            commands.append("replace tank")
        if self.player.lanterns > 0 and self.player.position not in self.lantern_positions.get(self.player.current_area, set()):
            commands.append("drop lantern")
        if self.player.has_harpoon and self.player.harpoon_ammo > 0:
            commands.append("use harpoon")
        if self.cell_at(self.player.position).feature == "treasure":
            commands.append("take treasure")
        return commands

    def perform(self, raw_command: str) -> TurnResult:
        command = raw_command.strip().lower()
        if not command:
            return TurnResult("Your breathing rattles in the regulator. Choose an action.")

        if not self.player.alive or self.victory:
            return TurnResult("The dive is already over.", game_over=True, victory=self.victory)

        if command == "quit":
            self.player.alive = False
            return TurnResult("You abort the dive and let the sea keep its secrets.", game_over=True)
        if command == "enter cave":
            return self._enter_cave()
        if command == "exit cave":
            return self._exit_cave_backtrack()
        if command == "use cave exit":
            return self._use_cave_exit()
        if command == "descend":
            return self._change_depth(1)
        if command == "ascend":
            return self._change_depth(-1)
        if command.startswith("ascend "):
            return self._change_depth(-self._parse_row_steps(command))
        if command.startswith("descend "):
            return self._change_depth(self._parse_row_steps(command))
        if command.startswith("move "):
            direction = command.split(" ", 1)[1]
            return self._move(direction)
        if command == "take harpoon":
            return self._take_harpoon()
        if command == "take spare tank":
            return self._take_tank()
        if command == "replace tank":
            return self._replace_tank()
        if command == "drop lantern":
            return self._drop_lantern()
        if command == "take treasure":
            return self._take_treasure()
        if command == "use harpoon":
            return self._use_harpoon()

        return TurnResult("That command disappears into the dark.")

    def _parse_row_steps(self, command: str) -> int:
        try:
            amount = int(command.split()[1])
        except (IndexError, ValueError):
            return 1
        return max(1, math.ceil(amount / self.current_area.meters_per_row))

    def _move(self, direction: str) -> TurnResult:
        deltas = {
            "east": (1, 0),
            "west": (-1, 0),
            "forward": (1, 0),
            "back": (-1, 0),
        }
        if direction not in deltas:
            return TurnResult("Move with east or west. Use ascend and descend to change depth rows.")

        dx, dy = deltas[direction]
        x, y = self.player.position
        new_pos = (x + dx, y + dy)

        if not (0 <= new_pos[0] < self.current_area.width):
            return TurnResult("Stone and open water fence you in that direction. You hold position.")

        threat_result = self._attempt_predator_escape(new_pos, 10, 2)
        if threat_result is not None:
            return threat_result
        return self._travel_to(new_pos, 10, 2, f"You fin {direction} along the depth line.")

    def _change_depth(self, row_delta: int) -> TurnResult:
        x, y = self.player.position
        target_y = y + row_delta

        if row_delta == 0:
            return TurnResult("You hover in place.")
        if self.player.current_area == "ocean" and target_y < 0:
            self.player.alive = False
            self.current_message = "You break the surface and abandon the treasure to the sea."
            return TurnResult(self.current_message, game_over=True)
        if target_y < 0:
            self.player.alive = False
            self.current_message = "You break the surface too soon and abandon the treasure to the sea."
            return TurnResult(self.current_message, game_over=True)
        if target_y >= self.current_area.height:
            return TurnResult("Black water or stone closes off any deeper route.")

        nitrogen_shift = 5 if row_delta > 0 else -4 * abs(row_delta)
        action_cost = 10
        message = "You descend to a colder band of water." if row_delta > 0 else "You rise toward thinner water."
        threat_result = self._attempt_predator_escape((x, target_y), action_cost, nitrogen_shift)
        if threat_result is not None:
            return threat_result
        result = self._travel_to((x, target_y), action_cost, nitrogen_shift, message)

        if (
            not result.game_over
            and self.player.current_area == "ocean"
            and row_delta < -1
            and self.player.nitrogen >= 35
        ):
            self.player.alive = False
            self.current_message = "You ascend too fast and the bends tears through you before you can recover."
            return TurnResult(self.current_message, game_over=True)
        return result

    def _travel_to(self, new_pos: Coord, action_cost: int, nitrogen_shift: int, message: str) -> TurnResult:
        destination = self.cell_at(new_pos)
        if not destination.traversable:
            self._tick_resources(action_cost=25, nitrogen_shift=1)
            self._refresh_message("A wall of stone and coral blocks your way.")
            return self._post_turn()

        self.player.position = new_pos
        self._tick_resources(action_cost=action_cost, nitrogen_shift=nitrogen_shift)
        self._refresh_message(message)
        self._advance_ink_on_movement()
        return self._post_turn()

    def _attempt_predator_escape(self, new_pos: Coord, action_cost: int, nitrogen_shift: int) -> Optional[TurnResult]:
        cell = self.cell_at(self.player.position)
        if cell.feature not in {"shark", "barracuda"}:
            return None

        feature = cell.feature
        if self.rng.random() < 0.60:
            self.player.alive = False
            if feature == "shark":
                self.current_message = "You try to flee, but the shark surges after you and tears the dive apart."
            else:
                self.current_message = "You kick away in panic, but the barracuda flashes forward and kills you."
            return TurnResult(self.current_message, game_over=True)

        destination = self.cell_at(new_pos)
        if not destination.traversable:
            self._tick_resources(action_cost=25, nitrogen_shift=1)
            self._refresh_message("A wall of stone and coral blocks your way.")
            return self._post_turn()

        self.player.position = new_pos
        self._tick_resources(action_cost=action_cost + 400, nitrogen_shift=nitrogen_shift)
        self._refresh_message("You narrowly escape and the animal loses interest.")
        self._advance_ink_on_movement()
        return self._post_turn()

    def _enter_cave(self) -> TurnResult:
        if self.player.current_area != "ocean" or self.cell_at(self.player.position).feature != "cave_entrance":
            return TurnResult("There is no cave entrance here.")
        self.player.current_area = "cave"
        self.player.position = self.cave_return_pos
        self._tick_resources(action_cost=30, nitrogen_shift=2)
        self._refresh_message("You slip through the cave mouth and the water goes still around you.")
        return self._post_turn()

    def _exit_cave_backtrack(self) -> TurnResult:
        if self.player.current_area != "cave" or self.cell_at(self.player.position).feature != "cave_return":
            return TurnResult("There is no clear route back to the ocean here.")
        self.player.current_area = "ocean"
        self.player.position = self.cave_entrance_pos
        self._tick_resources(action_cost=20, nitrogen_shift=-1)
        self._refresh_message("You backtrack out of the cave and return to the open ocean.")
        return self._post_turn()

    def _use_cave_exit(self) -> TurnResult:
        if self.player.current_area != "cave" or self.cell_at(self.player.position).feature != "cave_exit":
            return TurnResult("You do not see another exit here.")
        self.player.current_area = "ocean"
        self.player.position = self.cave_exit_ocean_pos
        self._tick_resources(action_cost=25, nitrogen_shift=-1)
        self._refresh_message("You squeeze through a crack in the cave and burst out into another stretch of ocean.")
        return self._post_turn()

    def _take_harpoon(self) -> TurnResult:
        cell = self.cell_at(self.player.position)
        if cell.feature != "harpoon":
            return TurnResult("There is no harpoon gun here.")
        self.player.has_harpoon = True
        self.player.harpoon_ammo = 3
        cell.feature = None
        self._tick_resources(action_cost=20, nitrogen_shift=1)
        self._refresh_message("You salvage a harpoon gun from a crate half-buried in silt. Three bolts remain.")
        return self._post_turn()

    def _take_tank(self) -> TurnResult:
        cell = self.cell_at(self.player.position)
        if cell.feature != "oxygen_tank":
            return TurnResult("There is no spare tank here.")
        tank_fill = self.rng.randint(int(self.tank_capacity * 0.6), self.tank_capacity)
        self.player.spare_tanks.append(tank_fill)
        cell.feature = None
        self._tick_resources(action_cost=15, nitrogen_shift=1)
        self._refresh_message(
            f"You secure a spare oxygen tank to your harness. Spare tanks: {len(self.player.spare_tanks)}."
        )
        return self._post_turn()

    def _replace_tank(self) -> TurnResult:
        if not self.player.spare_tanks:
            return TurnResult("You have no spare tanks to swap in.")
        replacement_psi = self.player.spare_tanks.pop()
        air_left = self.player.oxygen_psi
        self._tick_resources(action_cost=0, nitrogen_shift=0)
        self.player.oxygen_psi = replacement_psi
        if air_left > 0:
            self._refresh_message(
                "You swap in a fresh tank and abandon the remaining air in the old one."
            )
        else:
            self._refresh_message("You slam a spare tank into place and your air supply surges back.")
        return self._post_turn()

    def _drop_lantern(self) -> TurnResult:
        if self.player.lanterns <= 0:
            return TurnResult("Your harness is empty. No lanterns remain.")
        area_lanterns = self.lantern_positions.setdefault(self.player.current_area, set())
        if self.player.position in area_lanterns:
            return TurnResult("A lantern is already burning here.")
        self.player.lanterns -= 1
        area_lanterns.add(self.player.position)
        self._tick_resources(action_cost=10, nitrogen_shift=1)
        self._refresh_message("You clip a lantern into place and a soft circle of light opens around you.")
        return self._post_turn()

    def _take_treasure(self) -> TurnResult:
        cell = self.cell_at(self.player.position)
        if cell.feature != "treasure":
            return TurnResult("Your hands find only stone and drifting grit.")
        self.victory = True
        self._tick_resources(action_cost=20, nitrogen_shift=1)
        self.current_message = "Your gloves lock onto the lost chest. Gold glints in the dark and the dive is yours."
        return TurnResult(self.current_message, game_over=True, victory=True)

    def _use_harpoon(self) -> TurnResult:
        if not self.player.has_harpoon or self.player.harpoon_ammo <= 0:
            return TurnResult("You reach for a weapon that is not ready.")
        if self.player.current_area != "ocean":
            self.player.harpoon_ammo -= 1
            self._tick_resources(action_cost=15, nitrogen_shift=1)
            self._refresh_message("The harpoon thuds into cave stone and disappears into the gloom.")
            return self._post_turn()

        cell = self.cell_at(self.player.position)
        if cell.feature in {"shark", "barracuda"}:
            feature = cell.feature
            self.player.harpoon_ammo -= 1
            self._tick_resources(action_cost=25, nitrogen_shift=1)
            if self.rng.random() < 0.70:
                cell.feature = None
                extra_bolts = ""
                if self.rng.random() < 0.25:
                    self.player.harpoon_ammo += 2
                    extra_bolts = " The carcass thrashes once and two extra bolts tumble free into your hands."
                self._refresh_message(f"You fire point-blank and kill the {feature}.{extra_bolts}")
                return self._post_turn()

            self.player.alive = False
            if feature == "shark":
                self.current_message = "Your harpoon glances away, and the shark kills you before you can reload."
            else:
                self.current_message = "Your shot misses its mark, and the barracuda strikes before you can recover."
            return TurnResult(self.current_message, game_over=True)

        targets = []
        for feature, pos in (("shark", self.shark_pos), ("barracuda", self.barracuda_pos), ("octopus", self.octopus_pos)):
            if self.cell_at(pos, "ocean").feature != feature:
                continue
            distance = abs(pos[0] - self.player.position[0]) + abs(pos[1] - self.player.position[1])
            if distance <= 1:
                targets.append((feature, pos))

        self.player.harpoon_ammo -= 1
        self._tick_resources(action_cost=25, nitrogen_shift=1)

        if not targets:
            self._refresh_message("You fire into the dark and the bolt vanishes into open water.")
            return self._post_turn()

        feature, pos = targets[0]
        self.cell_at(pos, "ocean").feature = None
        if feature == "octopus":
            self._refresh_message("The harpoon strikes true before the octopus can cloud the water again.")
        else:
            self._refresh_message(f"The {feature} wheels away from the blast of bubbles and steel.")
        return self._post_turn()

    def _tick_resources(self, action_cost: int, nitrogen_shift: int) -> None:
        self.turn_count += 1
        self.player.oxygen_psi = max(0, self.player.oxygen_psi - action_cost)
        self.player.nitrogen = max(0, min(100, self.player.nitrogen + nitrogen_shift))

    def _advance_ink_on_movement(self) -> None:
        if self.player.inked_turns <= 0:
            return
        self.player.inked_turns -= 1
        if self.player.inked_turns == 0:
            self.current_message += " The ink wears off and your vision returns to normal."

    def _post_turn(self) -> TurnResult:
        self._resolve_environment()
        self._reveal_nearby()
        if self.player.oxygen_psi <= 0:
            self.player.alive = False
            self.current_message = "Your tank runs dry. Panic blooms and the sea takes the rest."
            return TurnResult(self.current_message, game_over=True)
        return TurnResult(self.current_message)

    def _resolve_environment(self) -> None:
        self.nearby_text = self.describe_nearby()
        cell = self.cell_at(self.player.position)

        if self.player.current_area == "ocean":
            if cell.feature == "octopus":
                self.player.inked_turns = 10
                self.current_message += " An octopus blasts ink across your mask and your world collapses to shadow."

            for feature, death_message in (
                ("shark", "A shark circles at arm's length. Hold steady, fire, or try to flee."),
                ("barracuda", "A barracuda hangs in front of you, rigid and ready. Fire or try to flee."),
            ):
                if cell.feature == feature:
                    self.current_message += f" {death_message}"
                    if not self.player.has_harpoon or self.player.harpoon_ammo <= 0:
                        self.current_message += " You have no way to defend yourself."

            if self.depth >= 50 and self.player.nitrogen < 90:
                self.player.nitrogen += 2

    def _refresh_message(self, text: str) -> None:
        self.current_message = text
