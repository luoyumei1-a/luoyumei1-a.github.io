import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from scholarly import scholarly
from scholarly.data_types import AuthorSource

# Request all four sections together. search_author_id() would fetch the
# same public profile once for basics and then again for the other sections.
logging.basicConfig(format="%(levelname)s: %(message)s")
scholarly.set_logger(True)
author = scholarly.fill(
    {
        "container_type": "Author",
        "scholar_id": "nOMD2YIAAAAJ",
        "source": AuthorSource.AUTHOR_PROFILE_PAGE,
        "filled": [],
    },
    sections=["basics", "indices", "counts", "publications"],
)
author["updated"] = str(datetime.now(timezone.utc).replace(tzinfo=None))
author["publications"] = {
    paper["author_pub_id"]: paper for paper in author["publications"]
}
badge = {
    "schemaVersion": 1,
    "label": "citations",
    "message": str(author["citedby"]),
}

results = Path("results")
results.mkdir(exist_ok=True)
for filename, payload in (("gs_data.json", author), ("gs_data_shieldsio.json", badge)):
    (results / filename).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
print(f"{author['name']}: {author['citedby']} citations")
