# Live demo (3 minutes, part D of the presentation)

**Before the talk:** open the dashboard *Where Ships Wait* (Workspace → Shared →
strudel_team_Port_Congestion_Analytics → ml_dashboard), let both pages load once so the queries are
warm, and clear all filters. Keep the screenshots (below) in the slide deck as a fallback.

| Time | Do | Say |
|---|---|---|
| 0:00 | Page "Where ships wait", no filters | "35 thousand port visits rebuilt from GPS alone. Two thirds of Houston arrivals wait at anchor." |
| 0:30 | Point at the three maps | "This is where ships wait. By far the biggest point is the Galveston Entrance anchorage (11 thousand visits), then Freeport and the Long Beach anchorages F and B." |
| 0:50 | Filter **Port = LA_LB** | "In 2021, a ship that anchored in LA waited 71 hours at the median; in 2024, 44." Point at the 2021 vs 2024 bars and the LA / Long Beach daily chart: 18 ships a day at anchor in 2021, 9 in 2024. |
| 1:30 | Switch to page "Prediction", clear the filter | "When a ship stops at anchor, the model predicts its wait. We test it only on October to December, months it never saw." |
| 1:50 | Point at the metric bars | "It beats the simple rule (median of port and vessel type): error 37 vs 38.5 hours, and AUC 0.65 vs 0.55 for waits over a day." |
| 2:20 | Point at "Short and long waits" and the error by port | "It helps most in LA, where the queue matters. But look here: for ships that waited under 12 hours it says 32, for ships that waited over 4 days it says 42. It can't see berth schedules, so it's an early estimate, not a schedule." |
| 2:45 | Point at feature importance | "It relies on the anchorage, the ship's size and draft, and how many ships are already waiting." |

**Fallback screenshots** (take them on 9 December after the final run, store in the slide deck):
1. Page 1 without filters.
2. Page 1 with Port = LA_LB.
3. Page 2 without filters.

If the dashboard is slow or the warehouse is stopped, switch to the screenshots and tell the same story.
