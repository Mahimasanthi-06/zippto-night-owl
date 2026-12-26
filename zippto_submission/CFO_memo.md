# CFO Memo — Zippto Night Owl
**Decision brief | 28 September–22 November 2026 (IST)**

## Recommendation
Do not expand night delivery or make free delivery universal in its current form. Night orders are generating a negative contribution margin of **₹21.52 per order**, compared with **₹97.17 per day order**. Keep the service available only while testing targeted changes that improve basket economics and reduce the cost to serve.

## What the data says
- The cleaned dataset contains **316,981 delivered orders** across the 16-week period. Since night launch, **173,726 delivered orders** were placed; **29,343 (16.89%)** were night orders.
- Night average GMV is **₹475.08**, below day AOV of **₹575.30**. Night on-time delivery is **80.31%**, versus **66.58%** during the day.
- Night refunds are **2.72% of GMV**, compared with **1.81%** for day orders. **85.72%** of customers with at least one night order placed two or more night orders.
- After including **₹2,060,800** of night store cost across **896 store-nights** (including store-nights with zero orders), night contribution margin is **–₹21.52/order**.
- Hyderabad has the weakest city-level night contribution margin at **–₹52.14/order**, followed by Gurugram at **–₹50.65/order**. Bengaluru is closest to break-even at **–₹1.77/order**.

## Experiment readout
Free delivery produced **0.7467 night orders per assigned user** (15,754 / 21,098) versus **0.6501** for control (13,589 / 20,902), a **14.85% lift**. The user-level Welch test gives **p = 1.66 × 10⁻¹⁰**; the bootstrap 95% CI for lift is **10.18% to 19.88%**. However, conversion differs by only **0.35 percentage points**, with a 95% CI spanning zero (–0.42 to 1.15 pp). Weekly lift falls from **6.12% in week 1** to **–0.45% in week 8**, so the effect may fade. AOV is essentially unchanged between experiment groups (₹475.54 free-delivery vs ₹474.54 control; order-level p = 0.707). Contribution per assigned user is ₹311.97 in free delivery vs ₹326.13 in control (difference –₹14.16; user-level p = 8.43 × 10⁻⁶); free-delivery night-order contribution is –₹32.91/order vs –₹8.31/order for control. Arm-level store cost is allocated over orders in occupied store-nights; the overall margin above separately includes empty store-nights.

## Actions
1. Prioritize a focused Hyderabad and Gurugram cost-to-serve review; test store-hour coverage, rider allocation and minimum basket thresholds.
2. Replace blanket free delivery with targeted, capped incentives and measure incremental contribution per assigned user—not order volume alone.
3. Run a follow-up randomized test long enough to measure persistence beyond the initial weeks. Pre-register contribution per assigned user as the primary guardrail, with conversion, frequency, AOV, on-time rate and refunds as secondary metrics.
4. Maintain a city-level night contribution dashboard and expand only where contribution margin is sustainably non-negative.

## Method notes
Night is 00:00–03:59 IST; launch date is 28 September 2026. Net revenue is 22% of (GMV less discount) plus delivery fee. Contribution margin subtracts rider cost, ₹7 packaging and ₹2,300 per night-enabled store per night. The store-night cost pool includes empty store-nights. Refunds are linked to their original order and attributed to the original order's city and day/night period. Experiment frequency uses every assigned customer as the denominator, including customers with zero night orders.
