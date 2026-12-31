# Stories handed over by Claude

Put one small file here for each story, for example `inbox/2027-01-01-chennai-metro.json`:

```json
{
  "about": "one plain line about the story",
  "links": [
    "https://www.dtnext.in/...",
    "https://www.thehindu.com/..."
  ]
}
```

The agent starts by itself, opens the links, checks the story and sends it to the editor's phone. Then it removes the file.

Rules it follows:
- Links must be articles from newsrooms in `agent/config.py` (`FEEDS` and `CONFIRM`). Others are ignored.
- It needs two newsrooms that do not belong together.
- Stories older than 7 days are refused.
- Nothing is posted without the editor's tap.

This folder is public. Never write names, phone numbers or anything private here.
