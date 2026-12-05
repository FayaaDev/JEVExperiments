---
title: "Challenge 1.1: Choosing the Right Plan"
subtitle: A Jev-powered pilot for Saudi mobile customers
template: doc
---

**Jev interprets what the customer needs and selects the best fit among verified plans.** Every recommendation uses Jev, including for switchers with measured usage. Customers complete one intake and get a recommendation, a conditional comparison, or a clear explanation that no verified plan fits.

## A Use Jev to build the customer profile

In one Arabic or English intake, collect a budget in SAR, any explicit must-haves, and a short description of expected use. Include where coverage matters and whether Wi-Fi is usually available. Switchers can add recent mobile data use and the period it covers. First-line buyers can describe their routine in their own words.

Ask Jev separate typed questions about that description in one request:

| Jev question | What the result changes |
| --- | --- |
| **Noul:** Does the customer describe regularly streaming video over mobile data? | Include video in the usage scenarios when the reply supports it. |
| **Noul:** Does the customer describe regularly using their phone as a hotspot? | Account for recurring hotspot use when the reply supports it. |
| **Noul:** Does the customer describe a change that makes recent usage less representative? | Keep measured usage as an anchor and widen the scenarios if the customer describes a relevant change. |
| **Choice:** Which preference does the customer's description emphasise: lower regular cost, fewer top-ups, or flexibility to switch? | Pair with a Noul that asks whether the description supports any option. If it does not, leave the preference unset. |

Check the probabilities before accepting an inferred preference. Keep omitted habits unknown, and preserve the customer's explicit requirements. Translate supported habits into documented light, typical, and heavy usage scenarios. Jev reads the behaviour; documented ranges turn it into estimated gigabytes.

## B Use Jev to compare verified plans

Give Jev a compact shortlist from a dated catalogue of STC, Mobily, Zain, and participating MVNO offers. Use official terms to establish eligibility, included features, and prices. Supply VAT-inclusive costs per scenario over the same period. Include top-ups, app-specific limits, initial fees, and regular costs after promotions. Exclude expired offers, unverified terms, and plans that fail confirmed requirements.

Ask Jev a **Choice** question: “Which shortlisted plan best fits this customer’s stated priorities and plausible usage?” Use the plan facts and profile as shared state. Ask a companion **Noul**: “Does any shortlisted plan have enough verified evidence to recommend it for this customer?” In the same batch, ask a **Noul** for each plan: “Does the verified evidence support recommending this plan to this customer?”

Batch one more **Choice** question per plausible usage scenario. Ask Jev which plan fits best at that usage level. Use the verified facts to check that each selected plan meets the scenario’s budget and data needs.

Use held-out examples to set thresholds for the fit answers and selected option probability. Show one recommendation when the evidence supports a clear winner across scenarios. If Jev finds different winners or coverage is unknown, show the conditions under which each plan fits. If nothing fits, explain what rules out a match. If Jev is unavailable, show that a recommendation is temporarily unavailable.

Display the chosen plan, the main reason based on the profile and verified terms, and one alternative when it adds value. Show estimated spend, when the alternative becomes cheaper, and the provider link and verification date.

## C Pilot the Jev workflow and measure real outcomes

1. **Check Jev before launch.** Label Saudi Arabic, English, and mixed-language examples. Cover first-line buyers, measured usage, vague habits, and promotions. Check that Jev preserves explicit requirements, leaves unsupported preferences unset, and picks a plan that reviewers consider defensible. Review both Jev calls on cases where the recommendation changes.
2. **Follow customers through one full renewal cycle.** Track actual spend including top-ups, and count a shortage when customers lose full-speed data or must buy a top-up. Track recommendation coverage, conditional results, uptake, and reporting rates. Report first-line buyers and switchers separately.
3. **Decide whether to expand.** Set acceptable spend, shortage, and recommendation coverage targets before launch. Use a switcher’s prior bill as context where available. Review first-line outcomes against the agreed targets. Keep improving Jev’s questions and evidence when results miss those targets.

The pilot tests whether the Jev workflow meets customer outcome targets. It does not estimate how much improvement Jev alone causes.

Design references: [TypeSafe question types](https://docs.typesafe.ai/primitives.md), [companion Noul](https://docs.typesafe.ai/patterns/companion-noul.md), and [model limitations](https://docs.typesafe.ai/model-jaggedness.md).
