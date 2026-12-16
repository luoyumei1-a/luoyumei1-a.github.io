import json
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from scholarly.author_parser import AuthorParser

SCHOLAR_ID = "nOMD2YIAAAAJ"
STATS = "https://raw.githubusercontent.com/luoyumei1-a/luoyumei1-a.github.io/google-scholar-stats"
BADGE = "https://google-scholar-badge.vercel.app/citations"


def get(url, **params):
    response = requests.get(url, params=params, timeout=(8, 25), allow_redirects=False)
    if response.status_code != 200:
        raise ValueError(f"HTTP {response.status_code} from {url.split('/')[2]}")
    return response


class PublicProfile:
    """Use scholarly's parser without its unbounded retries on HTTP 403."""

    def _get_soup(self, path):
        page = get("https://scholar.google.com" + path)
        soup = BeautifulSoup(page.content, "html.parser", from_encoding="utf-8")
        if not soup.select_one("#gsc_prf_in"):
            raise ValueError("No public profile in Scholar response")
        return soup


def full_profile(now):
    parser = AuthorParser(PublicProfile())
    data = parser.fill(parser.get_author(SCHOLAR_ID),
                       sections=["basics", "indices", "counts", "publications"])
    papers = {p["author_pub_id"]: p for p in data["publications"]}
    if not papers or not all(k.startswith(SCHOLAR_ID + ":") for k in papers):
        raise ValueError("Unexpected Scholar publication list")
    if type(data.get("citedby")) is not int or data["citedby"] <= 0:
        raise ValueError("No valid citation count")
    data.update(publications=papers, updated=now)
    return data


def cached_total(now):
    # This public badge exposes Google Scholar's all-time citations via SerpApi.
    # It can be cached for seven days. Do not roll back a newer direct count.
    badge = get(BADGE, user=SCHOLAR_ID).json()
    message = badge.get("message", "")
    if badge.get("label", "").lower() != "citations" or not message.isdecimal():
        raise ValueError("No numeric citation count from the Scholar badge")
    data = get(STATS + "/gs_data.json").json()
    if data["scholar_id"] != SCHOLAR_ID or int(message) < data["citedby"]:
        raise ValueError("Badge is stale or profile does not match")
    # Preserve publication details and their original update timestamp.
    data.update(citedby=int(message), citations_checked=now,
                citations_source="google-scholar-badge.vercel.app")
    return data


def main():
    now = str(datetime.now(timezone.utc).replace(tzinfo=None))
    try:
        author = full_profile(now)
        print("Updated Google Scholar profile")
    except (requests.RequestException, ValueError, AttributeError, IndexError, KeyError, TypeError) as exc:
        print(f"::warning::Scholar profile unavailable ({exc}). Checking cached total.")
        author = cached_total(now)

    badge = {"schemaVersion": 1, "label": "citations", "message": str(author["citedby"])}
    results = Path("results")
    results.mkdir(exist_ok=True)
    for name, data in (("gs_data.json", author), ("gs_data_shieldsio.json", badge)):
        (results / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print(f"{author['name']}: {author['citedby']} citations")


if __name__ == "__main__":
    main()
