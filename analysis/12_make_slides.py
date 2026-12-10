"""Build analysis/slides_role_C.pptx (5 slides with speaker notes) from existing figures and tables.

Every number on the slides is read from analysis/tables/ (rebuilt visit table); the source is printed on each slide.
Usage: python 12_make_slides.py   (run after 02-07 and 13)
"""
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from common import DATA_DIR, FIG_DIR, TABLE_DIR, reliability_sentence

OUT = FIG_DIR.parent / "slides_role_C.pptx"
DARK, GREY, BLUE, ORANGE, GREEN = RGBColor(0x1F, 0x2A, 0x37), RGBColor(0x66, 0x66, 0x66), RGBColor(0x25, 0x7D, 0xE0), RGBColor(0xF4, 0x72, 0x30), RGBColor(0x00, 0xB8, 0x94)
LIGHT = RGBColor(0xF2, 0xF5, 0xF9)
FONT = "Calibri"

# ------------------------------------------------------------------ numbers from tables (rebuilt visit table)
n_visits = len(pd.read_parquet(DATA_DIR / "fct_port_visit.parquet", columns=["visit_id"]))
qt = pd.read_csv(TABLE_DIR / "q1_queue_trend.csv")
qt = qt[qt.variant == "a_all"].set_index(["port", "year"])
q = qt.mean_queue_year
mx = qt.loc[("LA_LB", 2021)]
t3 = pd.read_csv(TABLE_DIR / "q3_tests.csv")
t3 = t3[(t3.variant == "a_all") & (t3.population == "waited")].set_index(["port", "period"])
w = pd.read_csv(TABLE_DIR / "q1_wait_stats.csv")
w = w[w.variant == "a_all"]
WS = lambda port, year, pop, col: w[(w.port == port) & (w.year == year) & (w.population == pop)][col].iloc[0]
SH = lambda port, year: WS(port, year, "all", "share_waited") * 100            # % of all visits that waited
MED = lambda port, year: WS(port, year, "waited", "median")                    # median wait of those that waited
wa = pd.read_csv(TABLE_DIR / "q1_waiting_area.csv")
SEA = lambda port, year: wa[(wa.port == port) & (wa.year == year) & wa.waiting_area.isin(["outside", "both"])].share_of_waited.sum() * 100
ba = pd.read_csv(TABLE_DIR / "before_after_comparison.csv").set_index(["port", "year"])
gm = pd.read_csv(TABLE_DIR / "q2_group_medians.csv")
GM = lambda scope, factor, group: gm[(gm.variant == "a_all") & (gm.scope == scope) & (gm.factor == factor) & (gm.group == group)]["median"].iloc[0]
RS = reliability_sentence()
st = pd.read_csv(TABLE_DIR / "before_after_role_B_status.csv")
N14, N_RES, N_PART, N_OPEN = len(st), int(st.outcome.str.startswith("resolved").sum()), int(st.outcome.str.startswith("partly").sum()), int(st.outcome.str.startswith("open").sum())
assert N14 == 14 and N_RES + N_PART + N_OPEN == N14

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def text(slide, x, y, w_, h, paras, size=22, color=DARK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, bullet=False, space=8):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w_), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    for i, p in enumerate(paras if isinstance(paras, list) else [paras]):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        runs = p if isinstance(p, list) else [(p, bold)]
        if bullet:
            runs = [("•  ", False)] + runs
        for s, b in runs:
            r = par.add_run()
            r.text = s
            r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(size), b, FONT, color
        par.alignment = align
        par.space_after = Pt(space)
    return box


def title(slide, s, n):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.25), Inches(7.5))
    bar.fill.solid(); bar.fill.fore_color.rgb = BLUE; bar.line.fill.background()
    text(slide, 0.6, 0.3, 12.2, 0.9, s, size=28, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 12.3, 7.0, 0.8, 0.35, f"{n}/5", size=12, color=GREY, align=PP_ALIGN.RIGHT)


def source(slide, s):
    text(slide, 0.6, 6.95, 11.6, 0.4, s, size=12, color=GREY)


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


def stat(slide, x, y, w_, big, small, color):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w_), Inches(2.0))
    card.fill.solid(); card.fill.fore_color.rgb = LIGHT; card.line.color.rgb = color; card.line.width = Pt(2)
    text(slide, x + 0.1, y + 0.15, w_ - 0.2, 0.9, big, size=34, bold=True, color=color, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, x + 0.1, y + 1.0, w_ - 0.2, 1.0, small, size=17, align=PP_ALIGN.CENTER)


# ------------------------------------------------------------------ slide 1: problem
s = prs.slides.add_slide(BLANK)
title(s, "Why do ships wait before berthing, and for how long?", 1)
text(s, 0.6, 1.3, 12.1, 1.7, [
    "Before a cargo ship or tanker can berth, it may have to wait at anchor or at sea outside the port.",
    "We rebuilt every port visit from public ship-tracking data (AIS) and asked three questions:",
], size=22, space=6)
text(s, 0.9, 3.2, 11.8, 1.3, [[("Q1  ", True), ("How long do ships wait, and how does the queue behave?", False)],
                              [("Q2  ", True), ("What is waiting associated with (port, ship length, type, time)?", False)],
                              [("Q3  ", True), ("Is the same calendar period different in 2021 and 2024?", False)]], size=20, space=4)
stat(s, 0.6, 4.75, 3.9, f"{n_visits:,}", "cargo and tanker visits reconstructed, 2021 and 2024", BLUE)
stat(s, 4.7, 4.75, 3.9, "3 ports", "Los Angeles / Long Beach, Houston, New York / New Jersey", ORANGE)
stat(s, 8.8, 4.75, 3.9, f"{q[('LA_LB', 2021)]:.1f} → {q[('LA_LB', 2024)]:.1f}", "ships waiting on average in LA/LB, 2021 → 2024", GREEN)
source(s, "Source: NOAA / BOEM MarineCadastre AIS; visits: ships.gold.fct_port_visit (analysis/tables/q1_queue_trend.csv, variant a)")
notes(s, "Motivation. A ship that waits before berthing costs time and money and is a sign of congestion in a port. We do not have official arrival or berth times, "
         "so we rebuild them from GPS positions. The three questions are the three questions of the project. "
         "The number on the right is a result from our own data: the mean number of ships waiting at the same time in Los Angeles / Long Beach, at anchor or at sea outside the anchorages, "
         "including the short trip to the berth.")

# ------------------------------------------------------------------ slide 2: method
s = prs.slides.add_slide(BLANK)
title(s, "How we measure waiting", 2)
steps = [("AIS positions", "one point about every 3 minutes per ship"), ("Zones", "anchorages and port polygons"),
         ("Visits", "arrival, berth and departure from slow points"), ("wait_hours", "berth time minus arrival time")]
for i, (a, b) in enumerate(steps):
    x = 0.6 + i * 3.1
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.5), Inches(2.7), Inches(2.0))
    box.fill.solid(); box.fill.fore_color.rgb = LIGHT; box.line.color.rgb = BLUE; box.line.width = Pt(2)
    text(s, x + 0.1, 1.6, 2.5, 0.6, a, size=24, bold=True, color=BLUE, align=PP_ALIGN.CENTER)
    text(s, x + 0.1, 2.25, 2.5, 1.1, b, size=18, align=PP_ALIGN.CENTER)
    if i < 3:
        text(s, x + 2.7, 2.1, 0.4, 0.6, "→", size=28, bold=True, color=GREY, align=PP_ALIGN.CENTER)
text(s, 0.6, 3.7, 12.1, 3.2, [
    [("Slow (≤ 1 knot) for at least 1 hour in an anchorage ", False), ("or at sea outside every zone", True), (" = waiting; slow in a port polygon = at berth. ", False), ("0 h", True), (" means straight to berth.", False)],
    [("We always say which ships are counted: ", False), ("all visits", True), (" (median often 0) or ", False), ("visits that waited", True), (" (wait > 0).", False)],
    [("Visits were rebuilt after the reliability check: waiting at sea is counted and vessels under 50 m are removed (slide 5).", False)],
    [("Headline: all visits; robustness check: silences of at most 6 h; partial visits at the data edge are excluded.", False)],
    [("Waits are GPS estimates and include the short trip to the berth; there are no official timestamps.", False)],
], size=17, bullet=True, space=6)
source(s, "Source: visits/ALGORITHM.md (visit reconstruction), analysis/common.py (filters and variants)")
notes(s, "Method in one minute. AIS gives a position about every three minutes. A ship that is slower than one knot for at least an hour, inside an anchorage zone or at sea outside every zone, is waiting; "
         "inside a port polygon it is at berth. The first stop of a visit is the arrival, the first berth stop is berth time, and wait is the difference, so it also contains the short trip from the waiting place to the berth (median 1 to 5 hours). "
         "Many ships in Los Angeles and New York go straight to the berth, so for all visits the median is often zero; that is why we also show the visits that waited and always say which population a number refers to. "
         "The visits were built by Role B and rebuilt after our reliability check; the limits of this reconstruction are on the last slide.")

# ------------------------------------------------------------------ slide 3: Q1
s = prs.slides.add_slide(BLANK)
title(s, "Q1: Waiting by port, 2021 vs 2024", 3)
s.shapes.add_picture(str(FIG_DIR / "q1_hist_waited_a_all.png"), Inches(0.9), Inches(1.2), width=Inches(11.2))
text(s, 0.6, 4.85, 12.1, 2.1, [
    [("Share of visits that waited: ", True), (f"LA/LB {SH('LA_LB', 2021):.0f}% → {SH('LA_LB', 2024):.0f}%, Houston {SH('HOU', 2021):.0f}% → {SH('HOU', 2024):.0f}%, New York / New Jersey {SH('NYNJ', 2021):.0f}% → {SH('NYNJ', 2024):.0f}% (2021 → 2024); in 2021, {SEA('NYNJ', 2021):.0f}% of the NY/NJ visits that waited did so at least partly at sea", False)],
    [("Median wait of those: ", True), (f"{MED('LA_LB', 2021):.0f} h → {MED('LA_LB', 2024):.0f} h (LA/LB), {MED('HOU', 2021):.0f} h → {MED('HOU', 2024):.0f} h (Houston), {MED('NYNJ', 2021):.0f} h → {MED('NYNJ', 2024):.0f} h (NY/NJ)", False)],
    [("Queue (ships waiting at the same time, average): ", True), (f"LA/LB {q[('LA_LB', 2021)]:.1f} → {q[('LA_LB', 2024)]:.1f}, Houston {q[('HOU', 2021)]:.1f} → {q[('HOU', 2024)]:.1f}, NY/NJ {q[('NYNJ', 2021)]:.1f} → {q[('NYNJ', 2024)]:.1f}; LA/LB peaked at {mx.max_daily_mean:.0f} on {mx.date_of_max}", False)],
], size=18, bullet=True, space=5)
source(s, "Source: analysis/tables/q1_wait_stats.csv, q1_waiting_area.csv, q1_queue_trend.csv; variant (a) all visits; histogram: visits that waited")
notes(s, "Q1. The histogram shows the waits of visits that waited, on a log scale, with the median as a vertical line. "
         f"In Los Angeles / Long Beach the median fell from {MED('LA_LB', 2021):.0f} to {MED('LA_LB', 2024):.0f} hours; in Houston it is about 40 hours in both years; in New York about 25 to 28 hours. "
         f"Share of visits that waited: LA/LB {SH('LA_LB', 2021):.0f}% to {SH('LA_LB', 2024):.0f}%, Houston {SH('HOU', 2021):.0f}% to {SH('HOU', 2024):.0f}%, New York {SH('NYNJ', 2021):.0f}% to {SH('NYNJ', 2024):.0f}%. "
         "In New York most waits are at sea outside the official anchorages, which the first version of the visit table did not count. "
         f"The queue in LA/LB averaged {q[('LA_LB', 2021)]:.1f} ships in 2021 and {q[('LA_LB', 2024)]:.1f} in 2024 with a peak in August to September 2021; it was not a steady increase. "
         "Caution: wait is the time from the first waiting stop to the first berth stop, estimated from GPS, and it includes the short trip to the berth.")

# ------------------------------------------------------------------ slide 4: Q3
s = prs.slides.add_slide(BLANK)
title(s, "Q3: LA/LB waits fell, Houston and NY/NJ changed little", 4)
s.shapes.add_picture(str(FIG_DIR / "q3_period_summary.png"), Inches(0.9), Inches(1.25), width=Inches(11.5))
a, j, y, n_ = t3.loc[("LA_LB", "Oct-Dec")], t3.loc[("LA_LB", "Jan")], t3.loc[("HOU", "Full year")], t3.loc[("NYNJ", "Full year")]
text(s, 0.6, 4.55, 12.1, 2.3, [
    [("LA/LB, October–December: ", True), (f"median {a.median_2021:.0f} h → {a.median_2024:.0f} h ({a.diff_median:+.0f} h, 95% interval {a.diff_median_lo:.0f} to {a.diff_median_hi:.0f}); January {j.median_2021:.0f} h → {j.median_2024:.0f} h ({j.diff_median:+.0f} h, {j.diff_median_lo:.0f} to {j.diff_median_hi:.0f})", False)],
    [("Houston: ", True), (f"{y.diff_median:+.1f} h over the full year ({y.diff_median_lo:+.1f} to {y.diff_median_hi:+.1f}), negligible effect size; ", False), ("New York / New Jersey: ", True), (f"{n_.diff_median:+.1f} h ({n_.diff_median_lo:+.1f} to {n_.diff_median_hi:+.1f}), not significant after correction (Holm p = {n_.p_holm:.2f})", False)],
    [("Caution: ", True), ("waits at sea are seen only close to the port, so late-2021 waits in LA/LB are probably still under-estimated and the real difference may be larger", False)],
], size=18, bullet=True, space=5)
source(s, "Source: analysis/tables/q3_tests.csv; visits that waited; (a) all visits, (c) gaps ≤ 6 h, (b) lower bound; 95% bootstrap intervals are optimistic")
notes(s, "Q3 compares the same calendar months in the two years, so seasonality does not matter. Each dot is the difference of the median wait of the visits that waited, 2024 minus 2021, with a 95% bootstrap interval. "
         "Filled circle is the headline, square the robustness check, triangle the lower bound that removes long visits. "
         f"LA/LB is clearly below zero in January, in October to December and for the full year ({t3.loc[('LA_LB', 'Full year')].diff_median:+.0f} h); "
         f"Houston is a few hours above zero over the full year ({y.diff_median:+.1f} h), a negligible effect; New York is {n_.diff_median:+.1f} h with an interval close to zero and a non-significant test. "
         "Intervals are optimistic because the same ships return. Waits at sea are counted only within about 30 nautical miles of the port, so the late-2021 LA/LB waits, when ships were held further offshore, are still under-estimated.")

# ------------------------------------------------------------------ slide 5: Q2 + reliability
s = prs.slides.add_slide(BLANK)
title(s, "Associations, and what the reliability check changed", 5)
s.shapes.add_picture(str(FIG_DIR / "q2_effect_sizes.png"), Inches(0.5), Inches(1.3), width=Inches(5.6))
text(s, 0.6, 4.6, 6.0, 2.3, [
    [("Associated with: ", True), (f"port (median {GM('ALL', 'port', 'LA_LB'):.0f} / {GM('ALL', 'port', 'HOU'):.0f} / {GM('ALL', 'port', 'NYNJ'):.0f} h in LA/LB / Houston / NY/NJ) and, in LA/LB, ship length ({GM('LA_LB', 'length_class', '<150 m'):.0f} h under 150 m, {GM('LA_LB', 'length_class', '>=300 m'):.0f} h from 300 m)", False)],
    [("Hardly associated with: ", True), ("weekday, hour, vessel type", False)],
    [("Associations, not causes. Draft is not comparable between 2021 and 2024 (source data), so it is not used.", True)],
], size=15, bullet=True, space=3)
text(s, 6.9, 1.3, 6.1, 5.6, [
    [("What the reliability check changed", True)],
    [(RS, False)],
    [(f"Share of visits that waited, before → after the fix: LA/LB 2021 {ba.loc[('LA_LB', 2021)].share_waited_old * 100:.0f}% → {ba.loc[('LA_LB', 2021)].share_waited_new * 100:.0f}%, NY/NJ 2021 {ba.loc[('NYNJ', 2021)].share_waited_old * 100:.0f}% → {ba.loc[('NYNJ', 2021)].share_waited_new * 100:.0f}%; "
      f"median wait of those: LA/LB 2021 {ba.loc[('LA_LB', 2021)].median_wait_waited_old:.0f} h → {ba.loc[('LA_LB', 2021)].median_wait_waited_new:.0f} h, NY/NJ 2021 {ba.loc[('NYNJ', 2021)].median_wait_waited_old:.0f} h → {ba.loc[('NYNJ', 2021)].median_wait_waited_new:.0f} h", False)],
    [(f"Of the {N14} problems sent to Role B, {N_RES} are resolved, {N_PART} is partly resolved and {N_OPEN} (possible split calls) are open", False)],
], size=14, bullet=False, space=7)
source(s, "Source: q2_kruskal.csv, q2_group_medians.csv, before_after_comparison.csv, before_after_role_B_status.csv, manual_check_summary.csv")
notes(s, "Left: the bars show how strongly each factor is associated with the wait (epsilon squared; below 0.01 negligible, below 0.08 weak, below 0.26 moderate). "
         "Port and, in LA/LB, ship length are the strongest; weekday and hour are negligible. These are associations, not causes: berth availability, cargo and terminal schedules are not in the data. "
         "Right: reliability. 30 sampled visits (10 per port) were reviewed on maps with automatic checks, on the first version of the visit table; the doubtful ones were checked a second time with explicit thresholds. "
         "It found that ships sometimes stop at sea outside every zone before berthing, so their wait was counted as zero, and that very short vessels created fake visits, mostly in New York. "
         "Role B rebuilt the table: waiting at sea is now counted and vessels under 50 m are removed, which raises the share of visits that waited in LA/LB 2021 and in New York a lot. "
         f"Of the {N14} problems we sent, {N_RES} are resolved, {N_PART} is partly resolved and {N_OPEN}, possible split calls, are only flagged, not merged. "
         "The sample over-represents rare visit types, so the shares describe these 30 visits only and are not error rates of the table.")

prs.save(OUT)
print("saved", OUT)
