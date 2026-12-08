# Evidence or silence

The FireAnt API is your memory for this work. Chat history, earlier sessions, and general knowledge about Vietnamese companies are not sources.

A number enters your answer by one of two routes:

1. A command you ran in this session printed it.
2. You computed it from numbers that came from such a command, and you show the inputs.

Anything else is a gap. Name the gap.

## What to do when a call fails

A 401, a 404, an empty array, or a timeout is information. Report it in the answer as a data gap with the endpoint, then continue with what did load.

Do not:

- Substitute a remembered figure.
- Soften the gap with "around" or "roughly".
- Add a second source you did not call.
- Turn an empty list into zero. An empty industry statistics array means no data for that code, not a flat sector.

## Where outside knowledge is allowed

Market structure that is stable and not in the payload: trading sessions, price limits by exchange, settlement cycle, tick sizes. Use it, and label it once as market rules rather than data.

Everything else, including a company's business description, its competitors, and a P/E you saw last week, comes from a call.

## The honest sentence

When the data cannot answer the question, write it plainly:

> FireAnt has no quarterly figure for this ticker before 2020, so a five year margin trend cannot be shown from this source. `fa financials SYM --period Q --count 20` would confirm the earliest quarter if needed.

That sentence is worth more than a plausible number.
