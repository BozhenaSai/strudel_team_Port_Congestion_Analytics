The Role B tables are ready for all of 2021 and 2024, and they're already in the where-ships-wait-ingestion Job (the last steps, after zones_and_dimensions). You can switch from the test table to the real ones.
Tables
 • ships.gold.fct_port_visit: 35,332 visits, one row per visit. Key: visit_id.
 • ships.gold.dim_vessel: vessel history (SCD2), 9,387 ships. A new version means a change of draft (loaded or unloaded), name or size. The current row has is_current = true.
 • ships.silver.silver_ais_zoned: cargo and tanker points with zone_id / zone_type (NULL outside zones), about 99M rows.
How to read fct_port_visit
 • arrival_ts is the start of the first stop (at anchor, or straight at berth). berth_ts is the start of the first berth stop, and departure_ts is the end of the last one.
 • wait_hours = berth_ts − arrival_ts. 0 means the ship didn't anchor and went straight to berth, which is what most ships do in NYNJ and LA_LB.
 • vessel_type is Cargo or Tanker (AIS can't tell container ships from bulk carriers). There are also vessel_type_code, length, width, draft_before and draft_after (both drafts are filled in 94% of visits).
 • All times are UTC.
Important for the analysis (C)
 • has_gaps is true for 20.5% of visits, but these are mostly outages in the NOAA data itself, not ships switching off AIS. For example, on April 24, 2024, 123 ships in Houston went silent at the same time for about 3 hours. Only 1.7% of visits have a gap longer than 6 hours. For a stricter filter, use max_gap_hours.
 • is_partial is true for visits at the edge of the data (visits in late December 2021 are cut off because January 2022 isn't loaded yet). It's best to exclude them.
 • A few ships stay at berth for weeks (repairs or lay-up), up to 53 days, so trim the tail of berth_hours.
 • HOU also includes Texas City, Galveston and Freeport.
 • For the manual check, use the visits/07_visit_map notebook. Enter a visit_id (or leave random and choose a port) to see the ship's track on a map with the zones. Orange means waiting at anchor, green means at berth, blue means moving. Send me the table of errors.
 • First numbers: the median wait of ships that anchored in LA_LB was 70.8 h in 2021 against 43.7 h in 2024. The share waiting more than 24 h was 24% against 15%. HOU and NYNJ barely changed.
Important for the model (D)
 • The prediction moment is arrival_ts. Don't use these as features: berth_ts, departure_ts, berth_hours, draft_after, n_berth_stops, berth_zone_id, has_gaps, max_gap_hours. They're computed after arrival, so they leak the future.
 • Safe to use: port_area, anchorage_zone_id, vessel_type, length, width, draft_before and the arrival time. Compute the "queue" and the 7-day average only from visits with an earlier arrival_ts.
 • If the model should only predict for ships that anchor, filter on wait_hours > 0 or anchorage_zone_id IS NOT NULL.
The algorithm, thresholds and limitations are described in visits/ALGORITHM.md (input for the Technical architecture doc and the README).The Role B tables are ready for all of 2021 and 2024, and they're already in the where-ships-wait-ingestion Job (the last steps, after zones_and_dimensions). You can switch from the test table to the real ones.
Tables
 • ships.gold.fct_port_visit: 35,332 visits, one row per visit. Key: visit_id.
 • ships.gold.dim_vessel: vessel history (SCD2), 9,387 ships. A new version means a change of draft (loaded or unloaded), name or size. The current row has is_current = true.
 • ships.silver.silver_ais_zoned: cargo and tanker points with zone_id / zone_type (NULL outside zones), about 99M rows.
How to read fct_port_visit
 • arrival_ts is the start of the first stop (at anchor, or straight at berth). berth_ts is the start of the first berth stop, and departure_ts is the end of the last one.
 • wait_hours = berth_ts − arrival_ts. 0 means the ship didn't anchor and went straight to berth, which is what most ships do in NYNJ and LA_LB.
 • vessel_type is Cargo or Tanker (AIS can't tell container ships from bulk carriers). There are also vessel_type_code, length, width, draft_before and draft_after (both drafts are filled in 94% of visits).
 • All times are UTC.
Important for the analysis (C)
 • has_gaps is true for 20.5% of visits, but these are mostly outages in the NOAA data itself, not ships switching off AIS. For example, on April 24, 2024, 123 ships in Houston went silent at the same time for about 3 hours. Only 1.7% of visits have a gap longer than 6 hours. For a stricter filter, use max_gap_hours.
 • is_partial is true for visits at the edge of the data (visits in late December 2021 are cut off because January 2022 isn't loaded yet). It's best to exclude them.
 • A few ships stay at berth for weeks (repairs or lay-up), up to 53 days, so trim the tail of berth_hours.
 • HOU also includes Texas City, Galveston and Freeport.
 • For the manual check, use the visits/07_visit_map notebook. Enter a visit_id (or leave random and choose a port) to see the ship's track on a map with the zones. Orange means waiting at anchor, green means at berth, blue means moving. Send me the table of errors.
 • First numbers: the median wait of ships that anchored in LA_LB was 70.8 h in 2021 against 43.7 h in 2024. The share waiting more than 24 h was 24% against 15%. HOU and NYNJ barely changed.
Important for the model (D)
 • The prediction moment is arrival_ts. Don't use these as features: berth_ts, departure_ts, berth_hours, draft_after, n_berth_stops, berth_zone_id, has_gaps, max_gap_hours. They're computed after arrival, so they leak the future.
 • Safe to use: port_area, anchorage_zone_id, vessel_type, length, width, draft_before and the arrival time. Compute the "queue" and the 7-day average only from visits with an earlier arrival_ts.
 • If the model should only predict for ships that anchor, filter on wait_hours > 0 or anchorage_zone_id IS NOT NULL.
The algorithm, thresholds and limitations are described in visits/ALGORITHM.md (input for the Technical architecture doc and the README).