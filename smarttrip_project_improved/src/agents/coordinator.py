from src.agents.research_agent import ResearchAgent
from src.agents.route_agent import RouteAgent
from src.agents.itinerary_agent import ItineraryAgent
from src.agents.models import UserRequest

class Coordinator:
    def __init__(self):
        self.research = ResearchAgent()
        self.route = RouteAgent()
        self.itinerary = ItineraryAgent()
        self.memory = {}

    def plan_trip(self, request: UserRequest):
        pois = self.research.find_pois(request.destination, request.interests)
        dm = self.route.compute_matrix(pois, mode=request.travel_mode)
        plan = self.itinerary.pack_greedy(pois, dm, request.start_date, request.end_date)
        self.memory['last_plan'] = plan
        return plan
