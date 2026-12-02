# Why the second lookup is fast

A three-scene example for the explainer-video skill. Each scene lists what is on screen, then the
narration. The numbers are an illustration, not measurements; a real video has a row for every
number in `sources.md`.

---

## 1. What this video covers

**On screen:** the title, a rule, and two lines that rise: "The slow path", "The fast path".

This short video shows why the second lookup is fast. First we'll follow the slow path, and then the fast one.

## 2. The slow path

**On screen:** four boxes: app, API, service, database. They light up one by one. A bar grows on the time axis to 2 seconds. A card: "4 hops · about 2 s".

The first time, the app asks the API. The API asks the service, and the service asks the database. That's four hops, and it takes about 2 seconds. Nothing is wrong here, but the user waits.

## 3. The fast path

**On screen:** the same four boxes; only app and API light up. A short bar on the same axis. A card: "The answer is kept for 15 minutes". Then three summary lines.

The second time, the API already has the answer. It kept a copy for 15 minutes, so it's back in a few milliseconds. In short: the first lookup pays the full cost, and every lookup after it is nearly free.
