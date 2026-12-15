# Overtime Equity Lens

**Which shifts should an operations team review when a blended overtime award rate hides a larger within-shift disparity?** This static visual analysis pairs a reproducible Python model with matched eligibility denominators. It uses only synthetic data and illustrates analytical methods, not actual employment outcomes or a legal fairness determination.

## Result preview

[Open the standalone interactive demo](https://rydham-analytics-previews-0100.vercel.app/overtime-equity-lens/)

![Synthetic award rates by shift and schedule group, including the shift-standardized gap.](./opportunity.svg)

The observed overtime award gap is 2.86 percentage points. Comparing both groups at a common shift mix puts it at 9.90 points.

## Decision and evidence

- In weeks 53–104, the flexible schedule group received **45.90%** of eligible overtime hours versus **43.04%** for the fixed schedule group. The raw gap was **2.86 percentage points**.
- At a common shift mix (both groups' pooled eligible-hour weights), the gap was **9.90 points**. The shift-mix effect hid **7.05 points**. Review within-shift award rules, rather than trying to fix the aggregate number by moving shifts.
- The 50% scenario closes half of that standardized gap, to **4.95 points**, by redistributing expected hours within each shift without changing its total awarded hours. Full equalization closes the standardized gap by construction; it is not a claim of demonstrated real-world impact.
- The result depends on scope. Team 2 in weeks 1–52 had a raw gap of **−4.81 points** but a standardized gap of **+2.24 points**.

## Run it

Requires Python 3.10+ and NumPy. The full run generates and audits **6,240,000** candidate opportunity facts (6,000 workers × 104 weeks × 10 offers). Grain is worker-week-offer, with a worker team and schedule group, shift, qualification, availability, requested hours and award outcome. Seed 28416 gives 9,522,400 eligible hours and 4,047,697 awarded hours across all generated facts. No oversized raw files are needed.

```sh
python -m pip install numpy
python lens.py
python lens.py --start 1 --end 52 --team 2 --equalize 1 --svg early-team.svg
python -m unittest -v
```

Each run emits the JSON evidence (including shift weights and award counts), and regenerates an SVG. The scenario preserves each shift's total awarded hours; the parameter is not a staffing capacity lever. No user data is read or transmitted.

## Methods and limitations

Eligibility means both qualified and available. Rates are hour-weighted, not the share of workers who received at least one award. Standardization controls for shift composition only; interpreting these data causally or legally would be inappropriate. Multiple candidate offers are not shift assignments; overlapping real worker hours, seniority contracts, staffing constraints and a real make-up policy are outside the simplified simulation. The modeled scenario uses fractional expected hours. Do not use it to allocate individual shifts.

| Demonstrated skill | Evidence |
| --- | --- |
| Data generation and denominator design | `lens.py` produces and audits six million candidate-offer facts; awards imply eligibility. |
| Standardized rates and policy sensitivity | `lens.py` compares observed and common-mix rates and conserves award hours. |
| Visual analytics | `opportunity.svg` is a generated, labeled dumbbell plot with units and scenario context. |
| Analytical UAT | `test_lens.py` tests mix-only toy evidence, full counts, sign reversal, conservation and figure labels. |
