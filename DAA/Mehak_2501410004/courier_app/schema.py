"""Domain data models, JSON loader, and synthetic network generator."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Shipment:
    """Single courier parcel/shipment waiting at the dispatch hub."""

    shipment_id: str
    destination: str
    weight: int
    value: int
    deadline: int
    priority: int = 3
    item_label: str = ""

    def __post_init__(self) -> None:
        if self.weight <= 0:
            raise ValueError(f"Shipment {self.shipment_id}: weight must be > 0, got {self.weight}")
        if self.value < 0:
            raise ValueError(f"Shipment {self.shipment_id}: value must be >= 0, got {self.value}")
        if self.deadline <= 0:
            raise ValueError(f"Shipment {self.shipment_id}: deadline must be > 0, got {self.deadline}")


class RoadNetwork:
    """Weighted road graph stored as an adjacency list."""

    def __init__(self, directed: bool = False) -> None:
        self.directed = directed
        self.adjacency: dict[str, list[tuple[str, float]]] = {}
        self.positions: dict[str, tuple[float, float]] = {}

    def add_location(self, loc_id: str, xy: tuple[float, float] | None = None) -> None:
        if loc_id not in self.adjacency:
            self.adjacency[loc_id] = []
        if xy is not None:
            self.positions[loc_id] = xy

    def add_road(self, src: str, dst: str, distance_km: float) -> None:
        if distance_km < 0:
            raise ValueError(f"Road ({src}, {dst}) cannot have negative distance: {distance_km}")
        self.add_location(src)
        self.add_location(dst)
        self.adjacency[src].append((dst, float(distance_km)))
        if not self.directed and src != dst:
            self.adjacency[dst].append((src, float(distance_km)))

    @property
    def locations(self) -> list[str]:
        return list(self.adjacency.keys())

    @property
    def vertex_count(self) -> int:
        return len(self.adjacency)

    @property
    def edge_count(self) -> int:
        deg_sum = sum(len(nbrs) for nbrs in self.adjacency.values())
        return deg_sum if self.directed else deg_sum // 2

    def neighbors_of(self, loc_id: str) -> list[tuple[str, float]]:
        return self.adjacency.get(loc_id, [])

    @classmethod
    def from_json_dict(cls, payload: dict[str, Any]) -> "RoadNetwork":
        net = cls(directed=bool(payload.get("directed", False)))
        for node in payload.get("nodes", []):
            if isinstance(node, str):
                net.add_location(node)
            else:
                xy = node.get("coord")
                net.add_location(node["id"], (float(xy[0]), float(xy[1])) if xy else None)
        for edge in payload.get("edges", []):
            net.add_road(edge["u"], edge["v"], float(edge["weight"]))
        return net


@dataclass
class LoadPlan:
    """Phase 2 output: prioritized shipments and optimal 0/1 Knapsack selection."""

    prioritized: list[Shipment]
    loaded: list[Shipment]
    postponed: list[Shipment]
    capacity: int
    used_weight: int
    total_value: int
    fill_percent: float
    dp_matrix: list[list[int]] | None = None
    sort_method: str = "bottom_up_merge"


@dataclass
class DispatchRoute:
    """Phase 3 output: shortest-path distances and ordered delivery tour."""

    hub: str
    visit_order: list[str]
    road_hops: list[str]
    segments: list[tuple[str, str, float, list[str]]]
    total_km: float
    dist_matrix: dict[str, dict[str, float]] = field(default_factory=dict)
    tsp_method: str = "nearest_neighbor"


@dataclass
class DispatchSummary:
    """Complete output across all phases with timing measurements."""

    scenario_title: str
    hub: str
    capacity: int
    load_plan: LoadPlan
    route: DispatchRoute
    stage_timings_ms: dict[str, float]


def load_dataset(path: str | Path) -> tuple[str, str, int, list[Shipment], RoadNetwork]:
    """Read a JSON scenario dataset into domain models."""
    p = Path(path)
    with p.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)

    title = raw.get("name", p.stem)
    hub = raw["depot"]
    capacity = int(raw["capacity"])
    net = RoadNetwork.from_json_dict(raw["graph"])
    shipments = [
        Shipment(
            shipment_id=s["parcel_id"],
            destination=s["destination"],
            weight=int(s["weight"]),
            value=int(s["value"]),
            deadline=int(s["deadline"]),
            priority=int(s.get("priority", 3)),
            item_label=s.get("description", ""),
        )
        for s in raw["parcels"]
    ]
    return title, hub, capacity, shipments, net


def build_synthetic_network(
    num_locations: int,
    num_shipments: int,
    capacity: int,
    density: float = 0.22,
    seed: int = 2501410004,
) -> tuple[str, str, int, list[Shipment], RoadNetwork]:
    """Create a connected random road network and shipment list for scaling experiments."""
    rng = random.Random(seed)
    net = RoadNetwork(directed=False)

    hub = "Central_Hub"
    loc_ids = [hub] + [f"Sector_{i:03d}" for i in range(1, num_locations)]
    for lid in loc_ids:
        net.add_location(lid, (round(rng.uniform(0, 60), 2), round(rng.uniform(0, 60), 2)))

    # Spanning tree ensures all sectors are reachable from Central_Hub.
    for i in range(1, num_locations):
        parent = rng.randrange(0, i)
        net.add_road(loc_ids[i], loc_ids[parent], round(rng.uniform(1.8, 11.5), 2))

    seen_edges = {
        tuple(sorted((u, v)))
        for u, nbrs in net.adjacency.items()
        for v, _ in nbrs
    }
    max_edges = (num_locations * (num_locations - 1)) // 2
    goal_edges = min(max_edges, max(num_locations - 1, int(max_edges * density)))
    tries = 0
    while len(seen_edges) < goal_edges and tries < goal_edges * 5:
        tries += 1
        u, v = rng.sample(loc_ids, 2)
        pair = tuple(sorted((u, v)))
        if pair not in seen_edges:
            seen_edges.add(pair)
            net.add_road(u, v, round(rng.uniform(2.5, 19.0), 2))

    destinations = loc_ids[1:] if num_locations > 1 else [hub]
    shipments: list[Shipment] = []
    for idx in range(1, num_shipments + 1):
        w = rng.randint(1, max(2, min(14, capacity // 3)))
        prio = rng.randint(1, 5)
        dl = rng.randint(1, 24)
        val = rng.randint(20, 65) + (6 - prio) * 14
        shipments.append(
            Shipment(
                shipment_id=f"S{idx:03d}",
                destination=rng.choice(destinations),
                weight=w,
                value=val,
                deadline=dl,
                priority=prio,
                item_label=f"Courier Package #{idx}",
            )
        )

    return f"Synthetic_{num_locations}L_{num_shipments}S", hub, capacity, shipments, net
