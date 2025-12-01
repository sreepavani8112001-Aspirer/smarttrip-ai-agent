# Architecture

High-level diagram:

User UI -> Coordinator -> (Research, Route, Itinerary, Budget) -> Google Places/Routes (or Mock)

Coordinator orchestrates agents and stores session memory. Agents communicate via compact JSON.
