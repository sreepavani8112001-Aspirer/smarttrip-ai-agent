"""google_api.py - lightweight wrappers for Places and Distance Matrix with mock fallback.
DO NOT INCLUDE API KEYS IN REPO. Provide GOOGLE_API_KEY via env var for real calls.
"""
import os, time, logging, requests
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

logger = logging.getLogger("smarttrip")
logging.basicConfig(level=logging.INFO)

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", None)
PLACES_TEXTSEARCH_ENDPOINT = "https://maps.googleapis.com/maps/api/place/textsearch/json"
PLACE_DETAILS_ENDPOINT = "https://maps.googleapis.com/maps/api/place/details/json"
DISTANCE_MATRIX_ENDPOINT = "https://maps.googleapis.com/maps/api/distancematrix/json"
DIRECTIONS_ENDPOINT = "https://maps.googleapis.com/maps/api/directions/json"

DEFAULT_MAX_POIS = 15

@dataclass
class POI:
    place_id: str
    name: str
    lat: float
    lng: float
    rating: Optional[float]
    user_ratings_total: Optional[int]
    types: List[str]
    est_duration_min: int = 60
    address: Optional[str] = None
    open_hours: Optional[Dict[str,Any]] = None

def _sleep_ratelimit(seconds: float = 0.1):
    time.sleep(seconds)

def _mock_pois(destination: str, interests: List[str], top_k: int = DEFAULT_MAX_POIS):
    logger.info("Using MOCK POIs (no API key).")
    sample = [
        {"place_id":"mock_p1","name":"Museum A","lat":41.3851,"lng":2.1734,"rating":4.6,"types":["museum"],"duration":90,"address":"Street 1"},
        {"place_id":"mock_p2","name":"Park B","lat":41.3870,"lng":2.1700,"rating":4.5,"types":["park"],"duration":60,"address":"Park Ave"},
        {"place_id":"mock_p3","name":"Cathedral C","lat":41.4036,"lng":2.1744,"rating":4.8,"types":["church","tourist_attraction"],"duration":75,"address":"Old Town"},
        {"place_id":"mock_p4","name":"Market D","lat":41.3818,"lng":2.1686,"rating":4.3,"types":["market"],"duration":45,"address":"Market St"},
        {"place_id":"mock_p5","name":"Beach E","lat":41.3744,"lng":2.1901,"rating":4.4,"types":["beach"],"duration":120,"address":"Seaside"},
    ]
    pois = []
    for r in sample[:top_k]:
        pois.append(POI(
            place_id=r['place_id'],
            name=r['name'],
            lat=r['lat'],
            lng=r['lng'],
            rating=r.get('rating'),
            user_ratings_total=None,
            types=r.get('types', []),
            est_duration_min=r.get('duration', 60),
            address=r.get('address')
        ))
    return pois

def places_text_search(query: str, location_bias: Optional[str] = None, top_k: int = DEFAULT_MAX_POIS) -> List[Dict[str,Any]]:
    if GOOGLE_API_KEY is None:
        # Return structured mock results
        return [{"place_id": p.place_id, "name": p.name, "geometry": {"location": {"lat": p.lat, "lng": p.lng}}, "rating": p.rating, "types": p.types, "vicinity": p.address, "est_duration": p.est_duration_min} for p in _mock_pois(query, [], top_k)]
    params = {"query": query, "key": GOOGLE_API_KEY}
    if location_bias:
        params["locationbias"] = location_bias
    resp = requests.get(PLACES_TEXTSEARCH_ENDPOINT, params=params, timeout=10)
    _sleep_ratelimit()
    if resp.status_code != 200:
        logger.warning(f"Places Text Search failed: {resp.status_code} {resp.text}")
        return []
    data = resp.json()
    return data.get('results', [])[:top_k]

def place_details(place_id: str, fields: List[str]) -> Dict[str,Any]:
    if GOOGLE_API_KEY is None:
        logger.info(f"MOCK Place Details for {place_id}")
        for p in _mock_pois('', []):
            if p.place_id == place_id:
                return {"result": {"place_id": p.place_id, "name": p.name, "geometry": {"location": {"lat": p.lat, "lng": p.lng}}, "rating": p.rating, "formatted_address": p.address, "opening_hours": {"weekday_text": ["9:00 AM – 5:00 PM"]}}}
        return {"result": {}}
    params = {"place_id": place_id, "fields": ",".join(fields), "key": GOOGLE_API_KEY}
    resp = requests.get(PLACE_DETAILS_ENDPOINT, params=params, timeout=10)
    _sleep_ratelimit()
    if resp.status_code != 200:
        logger.warning(f"Place Details failed: {resp.status_code} {resp.text}")
        return {}
    return resp.json()

def distance_matrix(origins: List[Dict[str,float]], destinations: List[Dict[str,float]], mode: str = "walking") -> Dict[str,Any]:
    if GOOGLE_API_KEY is None:
        logger.info("MOCK Distance Matrix (no API key)." )
        n = len(origins)
        rows = []
        for _ in range(n):
            row = {"elements": [{"status":"OK","duration":{"value":600,"text":"10 mins"},"distance":{"value":1000,"text":"1 km"}} for __ in range(n)]}
            rows.append(row)
        return {"rows": rows}
    def _to_str(lst):
        return "|".join([f"{p['lat']},{p['lng']}" for p in lst])
    params = {"origins": _to_str(origins), "destinations": _to_str(destinations), "mode": mode, "key": GOOGLE_API_KEY, "units": "metric"}
    resp = requests.get(DISTANCE_MATRIX_ENDPOINT, params=params, timeout=15)
    _sleep_ratelimit(0.2)
    if resp.status_code != 200:
        logger.warning(f"Distance Matrix failed: {resp.status_code} {resp.text}")
        return {}
    return resp.json()
