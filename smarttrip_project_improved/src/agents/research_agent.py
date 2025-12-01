from src.tools.google_api import places_text_search, place_details, POI
from typing import List

class ResearchAgent:
    def find_pois(self, destination: str, interests: List[str], top_k: int = 15) -> List[POI]:
        query = f"{destination} {' '.join(interests)}"
        raw = places_text_search(query, top_k=top_k)
        pois = []
        for r in raw:
            lat = r.get('geometry', {}).get('location', {}).get('lat')
            lng = r.get('geometry', {}).get('location', {}).get('lng')
            poi = POI(
                place_id=r.get('place_id'),
                name=r.get('name'),
                lat=lat or 0.0,
                lng=lng or 0.0,
                rating=r.get('rating'),
                user_ratings_total=r.get('user_ratings_total'),
                types=r.get('types', []),
                est_duration_min=r.get('est_duration', 60),
                address=r.get('vicinity') or r.get('formatted_address')
            )
            pois.append(poi)
        return pois
