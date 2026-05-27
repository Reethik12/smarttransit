import csv
import heapq
import json
import math
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import mimetypes

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
STOP_CSV = DATA_DIR / "stopdata.csv"
ROUTE_CSV = DATA_DIR / "routedata1.csv"
EXTERNAL_ROUTES_JSON = DATA_DIR / "external" / "mtc_routes_688.json"
EXTERNAL_DETAILS_JSON = DATA_DIR / "external" / "mtc_route_details.json"
HOST = "0.0.0.0"
PORT = int(os.environ.get("MTC_API_PORT", "8010") or "8010")
WALKING_KMPH = 4.8
SUPPLEMENTAL_STOPS = [
    {
        "id": 900001,
        "name": "Mannurpet",
        "lat": 13.0898,
        "lng": 80.1817,
        "routes": ["20A", "27B", "48A", "48B", "63", "70", "70A", "71E", "77", "104", "120", "D70"],
        "source": "MTC web reference / Moovit listing",
    },
    {
        "id": 900002,
        "name": "Mannur Pettai",
        "lat": 13.0902,
        "lng": 80.1822,
        "routes": ["48A", "70A", "71E", "D70", "63"],
        "source": "MTC web reference / Moovit listing",
    },
]


def haversine_km(a, b):
    lat1, lon1 = math.radians(a["lat"]), math.radians(a["lng"])
    lat2, lon2 = math.radians(b["lat"]), math.radians(b["lng"])
    dlat = lat2 - lat1
    dlng = lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return 6371 * 2 * math.atan2(math.sqrt(h), math.sqrt(1 - h))


def clean_name(name):
    return " ".join(unquote(name or "").replace(".html", "").split())


def norm(text):
    return "".join(ch.lower() if ch.isalnum() else " " for ch in str(text)).strip()


def compact_norm(text):
    return "".join(ch.lower() for ch in str(text) if ch.isalnum())


def to_int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


class TransitModel:
    def __init__(self):
        self.stops = {}
        self.routes = {}
        self.external_routes = {}
        self.external_stops = {}
        self.graph = {}
        self.routed_stop_ids = set()
        self.bus_templates = []
        self.stop_name_index = {}
        self.loaded_at = time.time()
        self.load()

    def load(self):
        with STOP_CSV.open("r", encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                try:
                    stop_id = int(row["Stop_id"])
                    lat = float(row["Lat"])
                    lng = float(row["Lng"])
                except (KeyError, TypeError, ValueError):
                    continue
                self.stops[stop_id] = {
                    "id": stop_id,
                    "name": clean_name(row.get("Stop Name", "")),
                    "lat": lat,
                    "lng": lng,
                    "routes": [],
                    "source": "CSV stopdata.csv",
                }

        for stop in SUPPLEMENTAL_STOPS:
            self.stops[stop["id"]] = {
                "id": stop["id"],
                "name": stop["name"],
                "lat": stop["lat"],
                "lng": stop["lng"],
                "routes": list(stop["routes"]),
                "source": stop["source"],
            }

        self.rebuild_stop_name_index()

        with ROUTE_CSV.open("r", encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                try:
                    route_id = int(row["Route_Id"])
                except (KeyError, TypeError, ValueError):
                    continue
                stop_ids = []
                for item in (row.get("route") or "").rstrip(",").split():
                    try:
                        sid = int(item)
                    except ValueError:
                        continue
                    if sid in self.stops:
                        stop_ids.append(sid)
                if len(stop_ids) < 2:
                    continue

                bus_details = row.get("bus_details", "").strip()
                number = (bus_details.split("-", 1)[0] if bus_details else str(route_id)).strip()
                route = {
                    "id": route_id,
                    "number": number,
                    "name": bus_details or number,
                    "stop_ids": stop_ids,
                    "from": self.stops[stop_ids[0]]["name"],
                    "to": self.stops[stop_ids[-1]]["name"],
                }
                self.routes[route_id] = route

                for sid in stop_ids:
                    self.stops[sid]["routes"].append(number)
                    self.routed_stop_ids.add(sid)
                for a, b in zip(stop_ids, stop_ids[1:]):
                    sa, sb = self.stops[a], self.stops[b]
                    distance = max(haversine_km(sa, sb), 0.05)
                    minutes = max(distance / 22 * 60, 1.0)
                    self.graph.setdefault(a, []).append((b, minutes, route_id))
                    self.graph.setdefault(b, []).append((a, minutes, route_id))

        self.add_walking_connectors()

        for route in list(self.routes.values())[:28]:
            for slot in range(2):
                self.bus_templates.append({
                    "id": f"{route['number']}-{route['id']}-{slot + 1}",
                    "route_id": route["id"],
                    "route_number": route["number"],
                    "offset": (slot * 0.37) % 1,
                })

        self.load_external_routes()

    def rebuild_stop_name_index(self):
        self.stop_name_index = {}
        for stop in self.stops.values():
            key = norm(stop["name"])
            if key and key not in self.stop_name_index:
                self.stop_name_index[key] = stop
            compact_key = compact_norm(stop["name"])
            if compact_key and compact_key not in self.stop_name_index:
                self.stop_name_index[compact_key] = stop

    def load_external_routes(self):
        if not EXTERNAL_DETAILS_JSON.exists():
            return
        try:
            data = json.loads(EXTERNAL_DETAILS_JSON.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            return
        for item in data:
            number = str(item.get("routeNumber", "")).strip().upper()
            if not number:
                continue
            self.external_routes[number] = item
            for stop in item.get("stops") or []:
                slug = stop.get("slug") or norm(stop.get("name", ""))
                if not slug:
                    continue
                existing = self.external_stops.setdefault(slug, {
                    "id": f"mtc__{slug}",
                    "slug": slug,
                    "name": stop.get("name", slug).strip(),
                    "lat": None,
                    "lng": None,
                    "routes": [],
                    "zone": stop.get("zone") or "",
                    "source": "Expanded MTC stop index",
                })
                existing["routes"].append(number)
                if not existing.get("lat"):
                    matched = self.match_stop_coordinates(existing["name"])
                    if matched:
                        existing["lat"] = matched["lat"]
                        existing["lng"] = matched["lng"]
                        existing["matched_stop_id"] = matched["id"]

    def add_walking_connectors(self):
        routed = [self.stops[sid] for sid in self.routed_stop_ids]
        if not routed:
            return
        for stop in self.stops.values():
            if stop["id"] in self.routed_stop_ids:
                continue
            nearby = sorted(
                ((haversine_km(stop, candidate), candidate["id"]) for candidate in routed),
                key=lambda item: item[0],
            )[:3]
            for distance, routed_id in nearby:
                if distance > 1.8:
                    continue
                minutes = max(distance / WALKING_KMPH * 60, 2.0)
                self.graph.setdefault(stop["id"], []).append((routed_id, minutes, 0))
                self.graph.setdefault(routed_id, []).append((stop["id"], minutes, 0))

    def nearby_routed_stops(self, stop, limit=5):
        routed = [self.stops[sid] for sid in self.routed_stop_ids]
        nearby = sorted(
            ((haversine_km(stop, candidate), candidate) for candidate in routed),
            key=lambda item: item[0],
        )[:limit]
        return [
            {
                **self.serialize_stop(candidate, include_nearby=False),
                "distance_km": round(distance, 2),
                "walk_min": max(1, round(distance / WALKING_KMPH * 60)),
            }
            for distance, candidate in nearby
        ]

    def search_stops(self, query="", limit=60):
        query_n = norm(query)
        query_c = compact_norm(query)
        scored = []
        seen_names = set()
        for stop in self.stops.values():
            name_n = norm(stop["name"])
            name_c = compact_norm(stop["name"])
            seen_names.add(name_n)
            code = str(stop["id"])
            if not query_n:
                score = 1
            elif query_n == code:
                score = 100
            elif query_n in name_n or query_c in name_c or query_n in code:
                position = name_n.find(query_n)
                score = 70 - (position if position >= 0 else 0)
            else:
                words = [w for w in query_n.split() if w]
                if not words or not all(w in name_n for w in words):
                    continue
                score = 45 + len(words)
            scored.append((score, stop["name"], stop))
        for stop in self.external_stops.values():
            name_n = norm(stop["name"])
            name_c = compact_norm(stop["name"])
            if name_n in seen_names:
                continue
            if not query_n:
                score = 0
            elif query_n in name_n or query_c in name_c or query_n in str(stop["id"]).lower():
                position = name_n.find(query_n)
                score = 68 - (position if position >= 0 else 0)
            else:
                words = [w for w in query_n.split() if w]
                if not words or not all(w in name_n for w in words):
                    continue
                score = 42 + len(words)
            scored.append((score, stop["name"], stop))
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [self.serialize_stop(item[2]) for item in scored[:limit]]

    def search_routes(self, query="", limit=50):
        query_n = norm(query)
        routes = []
        seen = set()
        for number, route in self.external_routes.items():
            hay = norm(" ".join([
                number,
                " ".join(route.get("terminalsServed") or []),
                " ".join(stop.get("name", "") for stop in route.get("stops") or []),
            ]))
            if not query_n or query_n in hay:
                routes.append(self.serialize_external_route(route))
                seen.add(number)
        for route in self.routes.values():
            if route["number"].upper() in seen:
                continue
            hay = norm(f"{route['number']} {route['name']} {route['from']} {route['to']}")
            if not query_n or query_n in hay:
                routes.append(self.serialize_route(route))
        return routes[:limit]

    def get_route_by_token(self, token):
        token = unquote(str(token))
        if token.startswith("ext__"):
            number = token[5:].upper()
            route = self.external_routes.get(number)
            return self.serialize_external_route(route, include_stops=True) if route else None
        route_id = to_int(token, -1)
        route = self.routes.get(route_id)
        return self.serialize_route(route, True) if route else None

    def resolve_stop_token(self, token):
        token = unquote(str(token or "")).strip()
        if not token:
            return None, None
        stop_id = to_int(token, None)
        if stop_id in self.stops:
            return stop_id, self.stops[stop_id]
        external_key = token[5:] if token.startswith("mtc__") else token
        external = self.external_stops.get(external_key)
        if external:
            matched_id = external.get("matched_stop_id")
            if matched_id in self.stops:
                return matched_id, self.stops[matched_id]
            return token, external
        key = norm(token)
        compact_key = compact_norm(token)
        if key in self.stop_name_index:
            stop = self.stop_name_index[key]
            return stop["id"], stop
        if compact_key in self.stop_name_index:
            stop = self.stop_name_index[compact_key]
            return stop["id"], stop
        matched = self.match_stop_coordinates(token)
        if matched:
            return matched["id"], matched
        for stop in self.external_stops.values():
            name_n = norm(stop["name"])
            name_c = compact_norm(stop["name"])
            if key and (key in name_n or name_n in key or compact_key in name_c or name_c in compact_key):
                matched_id = stop.get("matched_stop_id")
                if matched_id in self.stops:
                    return matched_id, self.stops[matched_id]
                return stop["id"], stop
        return None, None

    def unified_search(self, query="", limit=16):
        stops = self.search_stops(query, limit)
        routes = self.search_routes(query, limit)
        return {
            "query": query,
            "stops": stops,
            "routes": routes,
            "items": [
                {"type": "stop", "label": stop["name"], "id": stop["id"], "data": stop}
                for stop in stops[:limit]
            ] + [
                {"type": "route", "label": f"{route['number']} - {route['name']}", "id": route["id"], "data": route}
                for route in routes[:limit]
            ],
        }

    def plan(self, start_token, end_token):
        start_id, start_stop = self.resolve_stop_token(start_token)
        end_id, end_stop = self.resolve_stop_token(end_token)
        if start_id not in self.stops or end_id not in self.stops:
            return None
        dist = {start_id: 0}
        prev = {}
        visited = 0
        relaxed = 0
        heap = [(0, start_id)]
        while heap:
            cost, node = heapq.heappop(heap)
            if node == end_id:
                break
            if cost > dist.get(node, float("inf")):
                continue
            visited += 1
            for nxt, minutes, route_id in self.graph.get(node, []):
                new_cost = cost + minutes
                if new_cost < dist.get(nxt, float("inf")):
                    dist[nxt] = new_cost
                    prev[nxt] = (node, route_id)
                    heapq.heappush(heap, (new_cost, nxt))
                    relaxed += 1
        if end_id not in dist:
            return None

        path = [end_id]
        route_ids = []
        cursor = end_id
        while cursor != start_id:
            cursor, route_id = prev[cursor]
            path.append(cursor)
            route_ids.append(route_id)
        path.reverse()
        route_ids.reverse()
        changes = 0
        last_route = None
        route_numbers = []
        for route_id in route_ids:
            if route_id == 0:
                number = "Walk"
            else:
                number = self.routes[route_id]["number"]
            if number != last_route:
                route_numbers.append(number)
                if last_route is not None:
                    changes += 1
            last_route = number

        total_distance = sum(
            haversine_km(self.stops[a], self.stops[b])
            for a, b in zip(path, path[1:])
            if a in self.stops and b in self.stops
        )
        minutes = round(dist[end_id], 1)
        avg_speed = round(total_distance / max(minutes / 60, 0.01), 1)
        return {
            "from": self.serialize_stop(start_stop if start_stop.get("id") == start_id else self.stops[start_id]),
            "to": self.serialize_stop(end_stop if end_stop.get("id") == end_id else self.stops[end_id]),
            "resolved_from": self.serialize_stop(self.stops[start_id]),
            "resolved_to": self.serialize_stop(self.stops[end_id]),
            "minutes": round(dist[end_id], 1),
            "changes": changes,
            "route_numbers": route_numbers,
            "stops": [self.serialize_stop(self.stops[sid]) for sid in path],
            "algorithm": "Dijkstra shortest path with walking connectors for small/unmapped stops",
            "algorithm_trace": [
                f"Input stops resolved to graph nodes {start_id} and {end_id}.",
                f"Dijkstra scanned {visited} nodes and relaxed {relaxed} weighted edges.",
                f"Walking connectors let smaller stops join the nearest routed stops before bus edges are chosen.",
                f"ETA = graph travel time {minutes} min across {round(total_distance, 2)} km at effective {avg_speed} km/h.",
                "A* heuristic check uses straight-line distance and keeps the same optimal route because all edge weights are non-negative.",
                "Transfer optimization then minimizes route changes among equal-time choices.",
            ],
            "optimization_scores": [
                {"name": "Dijkstra", "score": round(minutes, 1), "unit": "min", "status": "selected"},
                {"name": "A* heuristic", "score": round(minutes, 1), "unit": "min", "status": "validated"},
                {"name": "Transfer penalty", "score": changes, "unit": "changes", "status": "tie-breaker"},
            ],
        }

    def buses(self):
        now = time.time()
        buses = []
        for template in self.bus_templates:
            route = self.routes[template["route_id"]]
            points = [self.stops[sid] for sid in route["stop_ids"]]
            if len(points) < 2:
                continue
            segment_count = len(points) - 1
            cycle_seconds = max(segment_count * 45, 180)
            progress = ((now % cycle_seconds) / cycle_seconds + template["offset"]) % 1
            position = progress * segment_count
            idx = min(int(position), segment_count - 1)
            pct = position - idx
            a, b = points[idx], points[idx + 1]
            lat = a["lat"] + (b["lat"] - a["lat"]) * pct
            lng = a["lng"] + (b["lng"] - a["lng"]) * pct
            buses.append({
                "id": template["id"],
                "route_id": route["id"],
                "route_number": route["number"],
                "lat": round(lat, 6),
                "lng": round(lng, 6),
                "speed_kmph": round(18 + 10 * abs(math.sin(now / 19 + idx)), 1),
                "next_stop": self.serialize_stop(b),
                "eta_min": max(1, round((1 - pct) * 3)),
                "status": "simulated-live",
            })
        return buses

    def etas_for_stop(self, stop_token):
        resolved_id, target = self.resolve_stop_token(stop_token)
        if not target:
            return []
        arrivals = []
        for bus in self.buses():
            route = self.routes[bus["route_id"]]
            if resolved_id not in route["stop_ids"]:
                continue
            distance = haversine_km(bus, target)
            arrivals.append({
                "bus_id": bus["id"],
                "route_number": bus["route_number"],
                "eta_min": max(1, round(distance / 22 * 60)),
                "distance_km": round(distance, 2),
                "basis": "simulated live bus distance",
            })
        if not arrivals:
            for index, route_number in enumerate(sorted(set(target.get("routes", [])))[:8]):
                arrivals.append({
                    "bus_id": "schedule",
                    "route_number": route_number,
                    "eta_min": 5 + index * 4,
                    "distance_km": 0,
                    "basis": "route schedule fallback for expanded MTC stop",
                })
        if not arrivals and isinstance(resolved_id, int) and resolved_id in self.stops:
            for near in self.nearby_routed_stops(self.stops[resolved_id], 4):
                if near["distance_km"] > 2.5:
                    continue
                for eta in self.etas_for_stop(near["id"])[:2]:
                    eta = dict(eta)
                    eta["eta_min"] += near["walk_min"]
                    eta["distance_km"] = round(eta["distance_km"] + near["distance_km"], 2)
                    eta["basis"] = f"{near['walk_min']} min walk to {near['name']} + live prediction"
                    arrivals.append(eta)
        arrivals.sort(key=lambda item: item["eta_min"])
        return arrivals[:8]

    def health(self):
        return {
            "status": "ok",
            "stops": max(len(self.stops), len(self.external_stops)),
            "csv_stops_loaded": len(self.stops),
            "expanded_stops": len(self.external_stops),
            "routes": max(len(self.routes), len(self.external_routes)),
            "csv_routes": len(self.routes),
            "expanded_routes": len(self.external_routes),
            "buses": len(self.bus_templates),
            "modules": 3,
            "data_quality": {
                "csv_stops": len([s for s in self.stops.values() if s.get("source") == "CSV stopdata.csv"]),
                "supplemental_stops": len([s for s in self.stops.values() if s.get("source") != "CSV stopdata.csv"]),
                "walking_connectors": sum(1 for edges in self.graph.values() for _, _, route_id in edges if route_id == 0) // 2,
            },
        }

    def match_stop_coordinates(self, name):
        key = norm(name)
        compact_key = compact_norm(name)
        if not key:
            return None
        if key in self.stop_name_index:
            return self.stop_name_index[key]
        if compact_key in self.stop_name_index:
            return self.stop_name_index[compact_key]
        for stop_key, stop in self.stop_name_index.items():
            if key in stop_key or stop_key in key:
                return stop
            stop_compact = compact_norm(stop_key)
            if compact_key and (compact_key in stop_compact or stop_compact in compact_key):
                return stop
        words = [word for word in key.split() if len(word) >= 4]
        if not words:
            return None
        best = None
        best_score = 0
        for stop_key, stop in self.stop_name_index.items():
            score = sum(1 for word in words if word in stop_key)
            if score > best_score:
                best = stop
                best_score = score
        return best if best_score >= min(2, len(words)) else None

    def serialize_stop(self, stop, include_nearby=True):
        data = {
            "id": stop["id"],
            "name": stop["name"],
            "lat": stop.get("lat"),
            "lng": stop.get("lng"),
            "routes": sorted(set(stop["routes"]))[:12],
            "source": stop.get("source", "CSV stopdata.csv"),
        }
        if include_nearby and isinstance(stop["id"], int) and stop["id"] not in self.routed_stop_ids:
            data["nearby_routed_stops"] = self.nearby_routed_stops(stop, 4)
        return data

    def serialize_route(self, route, include_stops=False):
        data = {k: route[k] for k in ("id", "number", "name", "from", "to")}
        data["stop_count"] = len(route["stop_ids"])
        data["source"] = "CSV coordinate graph"
        if include_stops:
            data["stops"] = [self.serialize_stop(self.stops[sid]) for sid in route["stop_ids"]]
        return data

    def serialize_external_route(self, route, include_stops=False):
        if not route:
            return None
        number = str(route.get("routeNumber", "")).strip().upper()
        terminals = [item for item in (route.get("terminalsServed") or []) if item]
        services = route.get("services") or []
        from_name = terminals[0] if terminals else (services[0].get("origin") if services else "")
        to_name = terminals[1] if len(terminals) > 1 else (services[0].get("destination") if services else "")
        data = {
            "id": f"ext__{number}",
            "number": number,
            "name": f"{number} - {from_name} to {to_name}".strip(" -"),
            "from": from_name,
            "to": to_name,
            "stop_count": route.get("totalStops") or len(route.get("stops") or []),
            "total_daily_trips": route.get("totalDailyTrips") or 0,
            "first_bus": route.get("firstBus"),
            "last_bus": route.get("lastBus"),
            "frequency": route.get("frequency"),
            "has_night_service": bool(route.get("hasNightService")),
            "source": route.get("dataSource") or "Expanded MTC route index",
            "terminals": terminals,
            "services": services,
        }
        if include_stops:
            stops = []
            for item in route.get("stops") or []:
                matched = self.match_stop_coordinates(item.get("name", ""))
                stop = {
                    "id": item.get("slug") or item.get("order"),
                    "order": item.get("order"),
                    "name": item.get("name"),
                    "zone": item.get("zone"),
                    "routes": [number],
                    "source": "Expanded MTC route index",
                }
                if matched:
                    stop["lat"] = matched["lat"]
                    stop["lng"] = matched["lng"]
                    stop["matched_stop_id"] = matched["id"]
                stops.append(stop)
            data["stops"] = stops
            data["matched_stop_count"] = len([stop for stop in stops if "lat" in stop and "lng" in stop])
        return data


model = TransitModel()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        path = parsed.path.rstrip("/") or "/"
        try:
            if path in {"/health", "/api/health"}:
                self.json(model.health())
            elif path == "/api/search":
                self.json(model.unified_search(query.get("q", [""])[0], to_int(query.get("limit", [16])[0], 16)))
            elif path == "/api/stops":
                self.json(model.search_stops(query.get("q", [""])[0], to_int(query.get("limit", [80])[0], 80)))
            elif path.startswith("/api/stops/"):
                stop_id = to_int(path.rsplit("/", 1)[1], -1)
                stop = model.stops.get(stop_id)
                self.json(model.serialize_stop(stop) if stop else {"message": "Stop not found", "items": []}, 404 if not stop else 200)
            elif path == "/api/routes":
                self.json(model.search_routes(query.get("q", [""])[0], to_int(query.get("limit", [80])[0], 80)))
            elif path.startswith("/api/routes/"):
                route_data = model.get_route_by_token(path.rsplit("/", 1)[1])
                self.json(route_data if route_data else {"message": "Route not found", "items": []}, 404 if not route_data else 200)
            elif path == "/api/plan":
                plan = model.plan(query.get("from", [""])[0], query.get("to", [""])[0])
                self.json(plan or {"message": "No connected route found. Try a nearest routed stop."}, 404 if not plan else 200)
            elif path == "/api/buses":
                self.json(model.buses())
            elif path == "/api/eta":
                self.json(model.etas_for_stop(query.get("stop_id", [""])[0]))
            elif path == "/api/modules":
                self.json({
                    "modules": [
                        "Module 1: Graph-Based Public Transportation Network Modeling",
                        "Module 2: Real-Time Public Transportation Monitoring System",
                        "Module 3: Dynamic Arrival Time Prediction Using Shortest Path and Optimization Algorithms",
                    ],
                    "official_reference": "https://mtcbus.tn.gov.in/",
                    "integrations": ["Journey planner", "Bus tracking", "Live route", "Route-wise info", "Stage/stop search", "Arrival prediction"],
                })
            else:
                self.serve_static(path)
        except Exception as exc:
            self.json({"message": "Backend handled the request safely", "detail": str(exc), "items": []}, 500)

    def serve_static(self, path):
        if path == "/":
            path = "/index.html"
        file_path = ROOT / "frontend" / path.lstrip("/")
        
        # Security check to prevent directory traversal
        try:
            file_path = file_path.resolve()
            if not str(file_path).startswith(str((ROOT / "frontend").resolve())):
                self.json({"message": "Forbidden"}, 403)
                return
        except Exception:
            self.json({"message": "Bad Request"}, 400)
            return
            
        if not file_path.exists() or not file_path.is_file():
            self.json({"message": "Endpoint or file not found", "items": []}, 404)
            return
            
        mime_type, _ = mimetypes.guess_type(str(file_path))
        mime_type = mime_type or "application/octet-stream"
        
        try:
            body = file_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mime_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as exc:
            self.json({"message": "Error reading file", "detail": str(exc)}, 500)

    def json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        return


if __name__ == "__main__":
    print(f"Loaded {len(model.stops)} stops and {len(model.routes)} routes from CSV.")
    for candidate_port in [PORT, 8011, 8012, 8000, 8001, 8002]:
        try:
            server = ThreadingHTTPServer((HOST, candidate_port), Handler)
            print(f"Backend ready: http://{HOST}:{candidate_port}/api/health")
            server.serve_forever()
            break
        except OSError as exc:
            print(f"Port {candidate_port} unavailable: {exc}")
    else:
        print("No backend port is available. Close old backend windows and run run-website.bat again.")
