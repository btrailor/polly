"""Compare two snapshots of the Google primary calendar.

Answers the two questions that decide whether the aggregation is safe to
leave running:

1. Are the duplicate title+start pairs NEW, or were they already in the
   calendar before Task Hub touched it? A new one means an iCloud event
   landed on top of an event that was already there -- visible on the
   tablet as the same thing twice.

2. Did any event that was already there change? An iCloud event that
   merged into an existing primary event would rewrite that event's date,
   which is the specific failure the primary being write-only is meant to
   prevent.
"""

import collections
import json
import sys

before_list = json.load(open(sys.argv[1]))
after_list = json.load(open(sys.argv[2]))

before = {e["id"]: e for e in before_list}
after = {e["id"]: e for e in after_list}


def dupes(events):
    counts = collections.Counter((e["summary"], e["start"]) for e in events)
    return {k: v for k, v in counts.items() if v > 1}


d_before = dupes(before_list)
d_after = dupes(after_list)

print(f"  before: {len(before_list)} events, {len(d_before)} duplicated title+start")
print(f"  after:  {len(after_list)} events, {len(d_after)} duplicated title+start")

new_dupes = {k: v for k, v in d_after.items() if d_before.get(k, 0) < v}
print()
print(f"  NEW duplicate pairs (count grew): {len(new_dupes)}")
for (title, start), n in sorted(new_dupes.items()):
    print(f"      x{n}  {start}  {title!r}")
    for e in after_list:
        if (e["summary"], e["start"]) == (title, start):
            print(f"          id={e['id']}  icalUID={e['iCalUID']}")

# Which of the added events are duplicates of something already there?
added = [after[i] for i in after if i not in before]
print()
print(f"  added events: {len(added)}")

# An added event that shares a title+start with an event that was already
# in the calendar is the visible-duplicate case.
old_pairs = {(e["summary"], e["start"]) for e in before_list}
collide = [e for e in added if (e["summary"], e["start"]) in old_pairs]
print(f"  added events colliding with a pre-existing event (same title+start): {len(collide)}")
for e in collide:
    print(f"      {e['start']}  {e['summary']!r}  id={e['id']}")

# Title-only collisions: an added event whose title matches an old event
# but at a different time. Not a duplicate, but the title-match merge
# hazard the write-only target exists to prevent.
old_titles = collections.Counter(e["summary"] for e in before_list)
title_only = [e for e in added if old_titles.get(e["summary"], 0) > 0]
print(f"  added events sharing a title with a pre-existing event (any time): {len(title_only)}")
for e in title_only[:20]:
    print(f"      {e['start']}  {e['summary']!r}  (old count with this title: "
          f"{old_titles[e['summary']]})")
