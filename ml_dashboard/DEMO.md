# Live demo (3 minutes, part D of the presentation)

**Before the talk:** open the dashboard *Where Ships Wait* (Workspace → Shared →
strudel_team_Port_Congestion_Analytics → ml_dashboard), let both pages load once so the queries are
warm, and clear all filters. Keep the screenshots (below) in the slide deck as a fallback.

| Time | Do | Say |
|---|---|---|
| 0:00 | Page "Where ships wait", no filters | "34 thousand port visits rebuilt from GPS alone. Seven in ten Houston arrivals wait before berthing, and in New York most waiting happens at sea, not in the anchorages." |
| 0:30 | Point at the three maps | "These are the official anchorages. By far the biggest is Galveston Entrance (11 thousand visits), then Freeport and the Long Beach anchorages F and B. But many ships wait at sea outside them; we only found that after the reliability check, and fixed it." |
| 0:50 | Filter **Port = LA_LB** | "In 2021 half of the ships coming to LA waited, for 88 hours at the median; in 2024 just over a quarter, for 41." Point at the 2021 vs 2024 bars and the LA / Long Beach daily chart: about 32 ships waiting on an average day in 2021, 11 in 2024. |
| 1:30 | Switch to page "Prediction", clear the filter | "When a ship stops to wait, the model predicts how long. We test it only on October to December, months it never saw." |
| 1:50 | Point at the metric bars | "It beats the simple rule (median of port and vessel type): error 41 vs 43 hours, and AUC 0.64 vs 0.54 for waits over a day." |
| 2:20 | Point at "Short and long waits" and the error by port | "It helps most in LA, where the queue matters. But look here: for ships that waited under 12 hours it says 35, for ships that waited over 4 days it says 43. It can't see berth schedules, so it's an early estimate, not a schedule." |
| 2:45 | Point at feature importance | "It relies most on where the ship waits, its size and draft, and how busy the last week was." |

**Fallback screenshots** (take them on 10 December after the final run, store in the slide deck):
1. Page 1 without filters.
2. Page 1 with Port = LA_LB.
3. Page 2 without filters.

If the dashboard is slow or the warehouse is stopped, switch to the screenshots and tell the same story.
