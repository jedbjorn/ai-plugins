# Report actual drift once

At final or partial delivery, use existing findings. Include departures from requirements,
prohibitions or the agreed check plan, even when corrected. Exclude routine choices, speculation
and approved scope changes. If none occurred, skip the report.

Group repeated incidents. Put open items first. Omit sensitive material, logs and conversations.
Run [report.py](../../../tools/report.py) by absolute path with Python 3.9+ and JSON on standard
input or as a file argument.

```json
{
  "title": "Orders filter",
  "scope": "Fit the mobile filter without changing desktop.",
  "drift": [{
    "title": "Desktop buttons moved",
    "encountered": "The mobile fix also wrapped the desktop toolbar.",
    "action": "Limited the rule to narrow screens.",
    "outcome": "Both views now match the brief.",
    "status": "resolved"
  }]
}
```

Use `open` for remaining or unverified impact. Mention outstanding issues before acceptance.
Link the returned `page` in chat. The helper requests the browser once. Pass `--no-browser` if
unavailable or unwanted. If needed, fill the [template](../../../templates/drift.html) with escaped
text locally or give the details in chat. Never restart review or block delivery for the report.
