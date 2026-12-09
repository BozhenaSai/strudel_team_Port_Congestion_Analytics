"""Build analysis/slides_role_C.pptx (5 slides with speaker notes) from existing figures and tables.

Numbers on the slides are read from analysis/tables/ where possible; the source is printed on each slide.
Usage: python 12_make_slides.py
"""
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from common import FIG_DIR, TABLE_DIR

OUT = FIG_DIR.parent / "slides_role_C.pptx"
DARK, GREY, BLUE, ORANGE, GREEN = RGBColor(0x1F, 0x2A, 0x37), RGBColor(0x66, 0x66, 0x66), RGBColor(0x25, 0x7D, 0xE0), RGBColor(0xF4, 0x72, 0x30), RGBColor(0x00, 0xB8, 0x94)
LIGHT = RGBColor(0xF2, 0xF5, 0xF9)
FONT = "Calibri"

# ------------------------------------------------------------------ numbers from tables
q = pd.read_csv(TABLE_DIR / "q1_queue_trend.csv")
q = q[q.variant == "a_all"].set_index(["port", "year"]).mean_queue_year
mx = pd.read_csv(TABLE_DIR / "q1_queue_trend.csv")
mx = mx[(mx.variant == "a_all") & (mx.port == "LA_LB") & (mx.year == 2021)].iloc[0]
t3 = pd.read_csv(TABLE_DIR / "q3_tests.csv")
t3 = t3[(t3.variant == "a_all") & (t3.population == "anchored")].set_index(["port", "period"])
w = pd.read_csv(TABLE_DIR / "q1_wait_stats.csv")
res = pd.read_csv(TABLE_DIR / "manual_check_summary.csv")
comb = res[(res.scope == "ALL") & res.basis.str.startswith("final")].iloc[0]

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
    text(slide, 0.6, 0.3, 12.2, 0.9, s, size=32, bold=True, anchor=MSO_ANCHOR.MIDDLE)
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
title(s, "Why do ships wait at anchor, and for how long?", 1)
text(s, 0.6, 1.3, 12.1, 1.7, [
    "Before a cargo ship or tanker can berth, it may have to wait at anchor outside the port.",
    "We rebuilt every port visit from public ship-tracking data (AIS) and asked three questions:",
], size=22, space=6)
text(s, 0.9, 3.2, 11.8, 1.3, [[("Q1  ", True), ("How long do ships wait, and how does the queue behave?", False)],
                              [("Q2  ", True), ("What is waiting associated with (port, ship length, type, time)?", False)],
                              [("Q3  ", True), ("Is the same calendar period different in 2021 and 2024?", False)]], size=20, space=4)
stat(s, 0.6, 4.75, 3.9, "35,332", "cargo and tanker visits reconstructed, 2021 and 2024", BLUE)
stat(s, 4.7, 4.75, 3.9, "3 ports", "Los Angeles / Long Beach, Houston, New York / New Jersey", ORANGE)
stat(s, 8.8, 4.75, 3.9, f"{q[('LA_LB', 2021)]:.1f} → {q[('LA_LB', 2024)]:.1f}", "ships waiting at anchor on average in Los Angeles / Long Beach, 2021 → 2024", GREEN)
source(s, "Source: NOAA / BOEM MarineCadastre AIS; visits: ships.gold.fct_port_visit (analysis/tables/q1_queue_trend.csv, variant a)")
notes(s, "Motivation. A ship that waits at anchor costs time and money and is a sign of congestion in a port. We do not have official arrival or berth times, "
         "so we rebuild them from GPS positions. The three questions are the three questions of the project. "
         "The number on the right is a result from our own data (mean number of ships waiting at anchor per day in Los Angeles / Long Beach).")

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
text(s, 0.6, 3.9, 12.1, 3.0, [
    [("Slow (≤ 1 knot) in an anchorage = waiting; slow in a port polygon = at berth. ", False), ("0 h", True), (" means the ship went straight to berth.", False)],
    [("We always say which ships are counted: ", False), ("all visits", True), (" (median usually 0) or ", False), ("anchored visits", True), (" (wait > 0).", False)],
    [("Headline: all visits. Robustness check: silences of at most 6 hours inside the visit. Partial visits at the edge of the data are excluded.", False)],
    [("Waits are estimated from GPS; there are no official timestamps to compare with.", False)],
], size=22, bullet=True, space=10)
source(s, "Source: visits/ALGORITHM.md (visit reconstruction), analysis/common.py (filters and variants)")
notes(s, "Method in one minute. AIS gives a position about every three minutes. A ship that is slower than one knot inside an anchorage zone is waiting; "
         "inside a port polygon it is at berth. The first stop of a visit is the arrival, the first berth stop is berth time, and wait is the difference. "
         "Most ships in Los Angeles and New York go straight to the berth, so for all visits the median is zero; that is why we show anchored visits separately and always say which population a number refers to. "
         "The visits were built by Role B; the limits of this reconstruction are on the last slide.")

# ------------------------------------------------------------------ slide 3: Q1
s = prs.slides.add_slide(BLANK)
title(s, "Q1: Waiting is common in Houston, rare in New York", 3)
s.shapes.add_picture(str(FIG_DIR / "q1_hist_anchored_a_all.png"), Inches(0.9), Inches(1.25), width=Inches(11.5))
text(s, 0.6, 4.85, 12.1, 2.0, [
    [("Share of visits that anchored: ", True), ("Los Angeles / Long Beach 32% → 23%, Houston 67% → 64%, New York / New Jersey about 10% (2021 → 2024)", False)],
    [("Median wait of ships that anchored: ", True), ("70 h → 43 h (LA/LB), 39 h → 42 h (Houston), 14 h → 15 h (NY/NJ)", False)],
    [("Queue: ", True), (f"LA/LB peaked at {mx.max_daily_mean:.0f} ships waiting on {mx.date_of_max} (not a steady rise)", False)],
], size=19, bullet=True, space=5)
source(s, "Source: analysis/tables/q1_wait_stats.csv, q1_queue_trend.csv; variant (a) all visits; population: anchored visits")
notes(s, "Q1. The histogram shows waits of ships that anchored, on a log scale. In Los Angeles / Long Beach the median fell from 70 to 43 hours; in Houston it is about 40 hours in both years; in New York about 14 hours. "
         "Share anchored: LA/LB 32% to 23%, Houston 67% to 64%, New York about 10%. The queue in LA/LB averaged 14.4 ships in 2021 and 6.8 in 2024 with a peak in August 2021; "
         "it was high in spring and from August to November, not a steady increase. Caution: wait is the time from first anchor stop to first berth stop, estimated from GPS.")

# ------------------------------------------------------------------ slide 4: Q3
s = prs.slides.add_slide(BLANK)
title(s, "2021 vs 2024: LA/LB waits fell, others barely changed", 4)
s.shapes.add_picture(str(FIG_DIR / "q3_period_summary.png"), Inches(0.9), Inches(1.25), width=Inches(11.5))
a, j, y = t3.loc[("LA_LB", "Oct-Dec")], t3.loc[("LA_LB", "Jan")], t3.loc[("HOU", "Full year")]
text(s, 0.6, 4.55, 12.1, 2.3, [
    [("LA/LB, October–December: ", True), (f"median {a.median_2021:.0f} h → {a.median_2024:.0f} h ({a.diff_median:+.0f} h, 95% interval {a.diff_median_lo:.0f} to {a.diff_median_hi:.0f}); January {j.median_2021:.0f} h → {j.median_2024:.0f} h", False)],
    [("Houston: ", True), (f"{y.diff_median:+.1f} h over the full year, a negligible effect size; ", False), ("New York / New Jersey: ", True), ("no detectable change", False)],
    [("Caution: ", True), ("2021 waits in LA/LB are probably under-estimated (the queue moved far offshore in late 2021), so the real difference may be larger", False)],
], size=19, bullet=True, space=5)
source(s, "Source: analysis/tables/q3_tests.csv; anchored visits; (a) all visits, (c) gaps ≤ 6 h, (b) lower bound; 95% bootstrap intervals are optimistic")
notes(s, "Q3 compares the same calendar months in the two years, so seasonality does not matter. Each dot is the difference of the median wait of anchored visits, 2024 minus 2021, with a 95% bootstrap interval. "
         "Filled circle is the headline, square the robustness check, triangle the lower bound that removes long visits. LA/LB is clearly below zero in January and October to December, and for the full year; "
         "Houston is a few hours above zero, a negligible effect; New York includes zero. Intervals are optimistic because the same ships return. "
         "The 2021 LA/LB waits are probably under-estimated because ships waited outside the anchorage zones in late 2021 (Role B).")

# ------------------------------------------------------------------ slide 5: Q2 + reliability
s = prs.slides.add_slide(BLANK)
title(s, "Associations and reliability of the results", 5)
s.shapes.add_picture(str(FIG_DIR / "q2_effect_sizes.png"), Inches(0.5), Inches(1.3), width=Inches(6.0))
text(s, 0.6, 4.9, 6.4, 2.0, [
    [("Associated with: ", True), ("port (median 55 / 40 / 14 h) and, in LA/LB, ship length (8 h under 150 m, 92 h from 300 m)", False)],
    [("Hardly associated with: ", True), ("weekday, hour, vessel type", False)],
    [("Associations, not causes.", True)],
], size=17, bullet=True, space=3)
text(s, 7.2, 1.4, 5.7, 5.4, [
    [("Reliability", True)],
    [(f"Reliability check: 30 sampled visits reviewed on maps with automatic checks (AI-assisted review): {int(comb['correct'])} correct, {int(comb['roughly_correct'])} roughly correct, {int(comb['error'])} errors; the sample over-represents rare visit types", False)],
    [("Waits outside the zones are not counted; vessels under 50 m create fake visits", False)],
    [("Waits are GPS estimates; same ships return, so p-values are optimistic", False)],
], size=20, bullet=False, space=8)
source(s, "Source: analysis/tables/q2_kruskal.csv (effect size ε²), q2_group_medians.csv, manual_check_summary.csv, errors_for_role_B.csv")
notes(s, "Left: the bars show how strongly each factor is associated with the wait (epsilon squared; below 0.01 negligible, below 0.08 weak, below 0.26 moderate). "
         "Port and, in LA/LB, ship length are the strongest; weekday and hour are negligible. These are associations, not causes: berth availability, cargo and terminal schedules are not in the data. "
         "Right: reliability. 30 sampled visits (10 per port) were reviewed on maps with automatic checks; the doubtful ones were checked a second time with explicit thresholds. "
         "It found that ships sometimes stop at sea outside every zone before berthing, so their wait is counted as zero, and that very short vessels create fake visits, mostly in New York. "
         "The sample over-represents rare visit types, so the shares describe these 30 visits only and are not error rates of the table.")

prs.save(OUT)
print("saved", OUT)
