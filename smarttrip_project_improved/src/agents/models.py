from dataclasses import dataclass
from typing import List, Optional

@dataclass
class UserRequest:
    destination: str
    start_date: str
    end_date: str
    interests: List[str]
    budget_tier: str = 'standard'
    travel_mode: str = 'walking'
