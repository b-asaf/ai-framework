# Clean Code — Performance

Check only what grows with the amount of data or traffic. No numeric targets and no speculative tuning.

- A query or remote call inside a loop (N+1): fetch in one call.
- A query, list or endpoint with no limit or pagination.
- Work repeated on every request or render that could be done once.
- A blocking call on a path that serves other requests or draws the UI.
- A nested loop over two collections that can both grow.

A finding names what grows and what it costs. It is BLOCKING when real data would make it fail or time out; otherwise NON-BLOCKING.

`[PERFORMANCE] <file>:<line> — <what grows and what it costs>`
