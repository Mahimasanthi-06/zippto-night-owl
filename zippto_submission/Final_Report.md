# Zippto Night Owl — Final Analysis Report

**Question:** Are late-night orders making or losing money?  
**Analysis period:** 28 September–22 November 2026 (IST)  
**Data:** Zippto Night Owl v1.1, 340,249 raw order rows

## Executive summary
Night delivery is currently value-negative on a fully loaded basis. Night orders make up **16.89%** of delivered orders since launch, but contribute **–₹21.52 per order**, compared with **₹97.17 per day order**. Hyderabad and Gurugram have the weakest night economics. The free-delivery experiment increased night-order frequency by **14.85%**, but did not materially increase conversion or AOV and reduced contribution per assigned user. Avoid a blanket rollout; test targeted incentives and cost-to-serve changes.

## Answers to the 12 business questions

| # | Business question | Answer |
|---:|---|---|
| 1 | Delivered orders after cleaning, all 16 weeks | **316,981** |
| 2 | Net GMV by city since launch, ranked | **1. Bengaluru ₹32,123,771.74**; **2. Mumbai ₹29,164,027.49**; **3. Gurugram ₹17,017,372.66**; **4. Hyderabad ₹16,815,852.52** |
| 3 | Share of orders since launch that are night | **16.89%** (29,343 / 173,726) |
| 4 | Average GMV, night vs day | **Night ₹475.08**; **Day ₹575.30** |
| 5 | On-time %, night vs day | **Night 80.31%**; **Day 66.58%** |
| 6 | Contribution margin per order, night vs day | **Night –₹21.52**; **Day ₹97.17**. Night store cost: ₹2,060,800 across 896 store-nights, including zero-order store-nights. |
| 7 | City with most negative night contribution margin/order | **Hyderabad: –₹52.14** (Gurugram: –₹50.65; Mumbai: –₹9.41; Bengaluru: –₹1.77) |
| 8 | Night repeat rate | **85.72%** of night customers placed 2+ night orders |
| 9 | Refund rate, night vs day | **Night 2.72%**; **Day 1.81%** |
| 10 | Duplicate order rows removed | **3,702** duplicate order-ID rows. Of these, 1,133 were exact row duplicates; the rest were alternate app/legacy representations of the same order. |
| 11 | Raw rows stamped in UTC | **102,224** |
| 12 | Experiment night orders per assigned user | **Free delivery 0.7467** (15,754 / 21,098); **Control 0.6501** (13,589 / 20,902); **+14.85% lift** |

`outputs/answer_table.csv` contains each answer and its SQL-equivalent query logic. The actual reproducible computations are in `analysis.py`.

## Data quality and cleaning
- Raw order rows: **340,249**.
- Unique order IDs after deduplication: **336,547**; **3,702** duplicate order-ID rows removed.
- Exact byte-for-byte duplicate rows: **1,133**.
- UTC-stamped `legacy_pos` rows: **102,224**; converted to IST. App timestamps were already local IST.
- Test rows removed after order-level deduplication: **900**.
- Clean delivered rows: **316,981**; refund rows: **10,005**; cancelled rows: **8,661**.
- City spellings normalized to Bengaluru, Mumbai, Gurugram and Hyderabad; no unmapped city values remained.
- Refund rows were linked to original delivered order IDs and attributed to the original order's city and night/day period.

## Experiment readout (M4)
- Primary metric: night delivered orders per assigned user, with all assigned users—including zero-order users—in the denominator.
- Free delivery: **0.7467** vs control **0.6501**, a **14.85% lift**. Welch p-value **1.66 × 10⁻¹⁰**; bootstrap 95% CI for lift **10.18% to 19.88%**.
- Conversion: **21.53%** vs **21.18%**, a **+0.35 percentage-point** difference; 95% CI **–0.42 to +1.15 pp**, which includes zero.
- AOV: **₹475.54** vs **₹474.54**; order-level p-value **0.707**, so no evidence of an AOV change.
- Contribution guardrail: night-order contribution after allocating occupied store-night costs is **–₹32.91/order** for free delivery vs **–₹8.31/order** for control. Contribution per assigned user is **₹311.97** vs **₹326.13** (difference **–₹14.16**, user-level Welch p-value **8.43 × 10⁻⁶**). This arm-level allocation spreads costs across orders in occupied store-nights; empty store-night costs are included in the overall night contribution calculation in Q6.
- Possible novelty/fade: weekly frequency lift trends from **+6.12% in week 1** to **–0.45% in week 8**. Treat this as a warning signal, not proof of a causal time trend by itself.

## CFO recommendation
Do not roll out free delivery universally. Night orders have negative fully loaded unit economics and free delivery raises order frequency without improving AOV, while contribution per assigned user is lower. Prioritize Hyderabad and Gurugram for cost-to-serve fixes; test targeted, capped incentives, minimum basket thresholds and better rider/store-hour allocation. Continue only where contribution margin becomes sustainably non-negative. See `CFO_memo.md` for the one-page decision brief.

## Methodology
- Night = 00:00–03:59 IST; day = all other hours.
- Since launch = 28 September 2026 00:00 IST onward.
- Net GMV = delivered GMV minus linked refunded GMV.
- Net revenue = 22% × (GMV − discount) + delivery fee.
- Contribution = net revenue − rider cost by order hour − ₹7 packaging − ₹2,300 per night-enabled store per night.
- There are 16 night-enabled stores and 56 nights in the observed post-launch delivered-order window: **896 store-nights**. The full store-night cost pool is included even where order count is zero.
- On-time = delivered minutes less than or equal to promised minutes.
- Duplicate rows are identified at the order-ID level after recognizing the paired app/legacy representations; the app-local record is preferred when both exist.
