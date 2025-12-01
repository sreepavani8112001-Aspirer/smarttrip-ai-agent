from src.tools.google_api import distance_matrix
class RouteAgent:
    def compute_matrix(self, pois, mode='walking'):
        origins = [{'lat': p.lat, 'lng': p.lng} for p in pois]
        return distance_matrix(origins, origins, mode=mode)
