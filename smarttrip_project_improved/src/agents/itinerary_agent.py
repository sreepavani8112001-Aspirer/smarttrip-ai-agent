from typing import List, Dict, Any, Optional
from src.tools.google_api import POI
from datetime import datetime, timedelta
import math, re

WALKING_BUFFER_MIN = 15  # buffer between POIs

def _parse_time_str(tstr: str) -> Optional[int]:
    """Parse a string like '9:00 AM' or '17:30' into minutes since midnight."""
    tstr = tstr.strip()
    # Try formats like '9:00 AM' or '09:00 AM' or '17:00'
    m = re.match(r'^(\d{1,2}):(\d{2})\s*([APMapm]*)', tstr)
    if m:
        hour = int(m.group(1))
        minute = int(m.group(2))
        ampm = m.group(3).strip().upper()
        if ampm == 'PM' and hour != 12:
            hour += 12
        if ampm == 'AM' and hour == 12:
            hour = 0
        return hour * 60 + minute
    # fallback: try HH:MM 24h
    try:
        parts = tstr.split(':')
        if len(parts) == 2:
            hour = int(parts[0])
            minute = int(parts[1])
            return hour * 60 + minute
    except:
        return None
    return None

def _extract_open_close(weekday_text: List[str]) -> Optional[tuple]:
    """From Google's weekday_text (e.g. ['9:00 AM – 5:00 PM']) extract (open_min, close_min).
    If parsing fails return None.
    """\    
    if not weekday_text or len(weekday_text) == 0:
        return None
    text = weekday_text[0]
    # Often format is like '9:00 AM – 5:00 PM' or 'Closed'
    parts = re.split('[–-]', text)
    if len(parts) >= 2:
        open_s = parts[0].strip()
        close_s = parts[1].strip()
        open_min = _parse_time_str(open_s)
        close_min = _parse_time_str(close_s)
        if open_min is not None and close_min is not None:
            return (open_min, close_min)
    return None


class ItineraryAgent:
    def pack_greedy(self, pois: List[POI], dm: Dict[str,Any], start_date: str, end_date: str):
        """Original simple greedy packer kept for backwards compatibility."""
        per_day = 6
        days = []
        n_days = max(1, (len(pois) + per_day - 1) // per_day)
        for d in range(n_days):
            day_pois = pois[d*per_day:(d+1)*per_day]
            slots = []
            current_min = 9*60
            for p in day_pois:
                slots.append({"place_id": p.place_id, "name": p.name, "start_min": current_min, "duration_min": p.est_duration_min, "lat": p.lat, "lng": p.lng})
                current_min += p.est_duration_min + 30
            days.append({"date": start_date, "slots": slots})
        total_travel_time = 0
        try:
            for row in dm.get('rows', []):
                for elem in row.get('elements', []):
                    if elem.get('status') == 'OK':
                        total_travel_time += int(elem.get('duration', {}).get('value', 0)) // 60
        except Exception:
            total_travel_time = 0
        estimated_cost = 100.0 * len(days)
        return {"days": days, "total_travel_time_min": total_travel_time, "estimated_cost": estimated_cost}

    def pack_time_window(self, pois: List[POI], dm: Dict[str,Any], start_date: str, end_date: str, travel_mode: str = 'walking'):
        """Improved packer:
        - Respects opening hours when available
        - Uses travel-time-aware nearest-neighbor greedy selection
        - Schedules across the span [start_date, end_date]
        - Adds buffers and waits if POI opens later
        """
        # Prepare travel time matrix in minutes
        n = len(pois)
        travel_min = [[0]*n for _ in range(n)]
        if dm and 'rows' in dm:
            try:
                for i, row in enumerate(dm['rows']):
                    for j, elem in enumerate(row.get('elements', [])):
                        if elem.get('status') == 'OK':
                            travel_min[i][j] = int(elem.get('duration', {}).get('value', 0)) // 60
                        else:
                            travel_min[i][j] = 30  # fallback
            except Exception:
                # fallback: uniform travel times
                travel_min = [[10]*n for _ in range(n)]
        else:
            travel_min = [[10]*n for _ in range(n)]

        # Parse dates
        try:
            start_dt = datetime.fromisoformat(start_date)
            end_dt = datetime.fromisoformat(end_date)
        except Exception:
            # fallback: single day
            start_dt = datetime.now()
            end_dt = start_dt
        delta_days = (end_dt - start_dt).days + 1
        if delta_days <= 0:
            delta_days = 1

        remaining = list(range(n))  # indices of POIs not yet scheduled
        days = []

        for day_offset in range(delta_days):
            day_date = (start_dt + timedelta(days=day_offset)).date().isoformat()
            # day start and end minutes (we assume 9:00 - 18:00 working window)
            day_start_min = 9*60
            day_end_min = 18*60
            current_min = day_start_min
            day_slots = []

            # If no remaining POIs, still append empty day
            if not remaining:
                days.append({'date': day_date, 'slots': []})
                continue

            # Choose a start POI: nearest to city center is not known; pick highest-rated feasible
            # We'll choose next POI greedy by: minimal (travel from last + wait if closed + duration)
            last_idx = None
            while current_min < day_end_min and remaining:
                best_idx = None
                best_score = None
                best_wait = 0
                for idx in remaining:
                    p = pois[idx]
                    # get open/close if possible
                    open_close = None
                    if getattr(p, 'open_hours', None):
                        try:
                            # open_hours may be dict with 'weekday_text' list
                            weekday_text = p.open_hours.get('weekday_text') if isinstance(p.open_hours, dict) else getattr(p.open_hours, 'weekday_text', None)
                            open_close = None
                            if weekday_text:
                                # try to parse
                                # use first entry as approximation
                                txt = weekday_text[0] if isinstance(weekday_text, list) and len(weekday_text) > 0 else None
                                if txt:
                                    parts = re.split('[–-]', txt)
                                    if len(parts) >= 2:
                                        o = parts[0].strip(); c = parts[1].strip()
                                        o_min = _parse_time_str(o); c_min = _parse_time_str(c)
                                        if o_min is not None and c_min is not None:
                                            open_close = (o_min, c_min)
                        except Exception:
                            open_close = None

                    # compute travel time from last or assume from 'start' (0)
                    travel = 0
                    if last_idx is None:
                        # assume starting from first POI without travel penalty (or city center); use 10 min
                        travel = 10
                    else:
                        travel = travel_min[last_idx][idx] if last_idx is not None and last_idx < len(travel_min) and idx < len(travel_min) else 10
                    arrive_min = current_min + travel
                    wait = 0
                    # if POI has opening hours try to wait until open, or skip if closing before arrival+duration
                    if open_close:
                        open_min, close_min = open_close
                        # if arrive before open, need to wait
                        if arrive_min < open_min:
                            wait = open_min - arrive_min
                            arrive_min = open_min
                        # if arrive after close or would end after close, consider infeasible
                        if arrive_min + p.est_duration_min > close_min:
                            # mark infeasible
                            continue
                    # compute score: prefer small (travel + wait + duration), but prefer higher rated
                    rating = p.rating or 3.0
                    score = (travel + wait + p.est_duration_min) / (rating)
                    if best_score is None or score < best_score:
                        best_score = score
                        best_idx = idx
                        best_wait = wait
                # if no feasible POI found break
                if best_idx is None:
                    break
                # schedule best_idx
                p = pois[best_idx]
                travel_time = 10 if last_idx is None else travel_min[last_idx][best_idx]
                start_time = current_min + travel_time + best_wait
                # ensure we didn't exceed day_end
                if start_time + p.est_duration_min > day_end_min:
                    break
                slot = {"place_id": p.place_id, "name": p.name, "start_min": start_time, "duration_min": p.est_duration_min, "lat": p.lat, "lng": p.lng}
                day_slots.append(slot)
                # advance current_min
                current_min = start_time + p.est_duration_min + WALKING_BUFFER_MIN
                last_idx = best_idx
                remaining.remove(best_idx)
            days.append({'date': day_date, 'slots': day_slots})

        # any leftover POIs append to last day overspill or list as unscheduled
        unscheduled = [pois[i].place_id for i in remaining]
        total_travel_time = 0
        try:
            for row in dm.get('rows', []):
                for elem in row.get('elements', []):
                    if elem.get('status') == 'OK':
                        total_travel_time += int(elem.get('duration', {}).get('value', 0)) // 60
        except Exception:
            total_travel_time = 0

        estimated_cost = 100.0 * len(days)
        return {"days": days, "total_travel_time_min": total_travel_time, "estimated_cost": estimated_cost, "unscheduled": unscheduled}
