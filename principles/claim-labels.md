# Claim labels

Four labels. Put one on every statement that is not plain data.

- **measured**: the API printed it. No label needed if the value carries a date and a source. Add the label when the number is surprising.
- **derived**: arithmetic you did. Show the inputs.
- **inferred**: your reading. Name the fact that would falsify it.
- **guess**: nothing behind it. Mark it or delete it.

## Examples that survive review

> HPG's P/E is 6.18 and its P/B is 1.14 (`fa indicators HPG`, fetched 2026-12-08). **measured**

> That is below the 7.9x median of the five largest steel names I screened (`fa screen --symbols ...`). **derived**

> The discount is consistent with a cycle peak in margins rather than a durable mispricing, because ROE of 19.8% is well above the 12% the company earned through 2023 to 2024. **inferred**. Falsifier: if Q4 margins hold at this level for two more quarters, the cycle explanation weakens.

## Wording that hides the label

- "The market expects..." with no measurable proxy.
- "Historically..." with no window.
- "Consensus is..." when you did not read a consensus.
- "This implies..." when the arithmetic has an unstated assumption.

Rewrite each one as: what you measured, over what window, from which call.

## Confidence

State confidence only when it changes what the reader does. "Low confidence, one quarter of data" is useful. "High confidence" with nothing behind it is decoration.

## The reversal test

Before you finish, read your own conclusion and ask what would make it wrong. If nothing in the data could, you wrote a belief, not an analysis.
