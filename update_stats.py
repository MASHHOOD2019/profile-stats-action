"""Update the STATS section of README.md with live GitHub API numbers.

Reads the GitHub API at run time (nothing is hardcoded):
  - merged pull requests by the user (Search API: type:pr author:<user> is:merged)
  - followers / following / public repo count (Users API)
  - total stars across all public repos (Repos API, paginated, sum of
    stargazers_count)

Auth: reads GITHUB_TOKEN from the environment. The token is optional for a
local dry run (the API then runs unauthenticated with a low rate limit);
the GitHub Action always passes it. The token is never written to any file
or printed.

Failure behaviour: every API call happens before the README is touched.
If any call fails (network error, non-200 status, bad JSON) the script
prints the error and exits non-zero, leaving the README unchanged. If the
README has no <!-- STATS:START --> / <!-- STATS:END --> markers, or the
new numbers are identical to the old ones, it also changes nothing.
"""

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

API_BASE = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
USERNAME = os.environ.get("USERNAME", "MASHHOOD2019")
README_PATH = os.environ.get("README_PATH", "README.md")

START_MARKER = "<!-- STATS:START -->"
END_MARKER = "<!-- STATS:END -->"


def api_get(path):
    """GET one API path. Returns the parsed JSON dict/list.

    Follows pagination for list endpoints via the Link header and returns
    the combined list. Raises RuntimeError on any failure.
    """
    url = API_BASE + path
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-stats-action",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN

    items = []
    while url:
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.load(resp)
                link = resp.headers.get("Link", "")
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(
                "GitHub API request failed: GET {} -> HTTP {}: {}".format(
                    url, exc.code, body
                )
            )
        except urllib.error.URLError as exc:
            raise RuntimeError(
                "GitHub API request failed: GET {} -> {}".format(url, exc.reason)
            )
        if isinstance(data, list):
            items.extend(data)
        else:
            return data
        url = None
        for part in link.split(","):
            if 'rel="next"' in part:
                url = part.split(";")[0].strip().strip("<>")
                break
    return items


def fetch_stats(username):
    """Return the live numbers for one user. Raises RuntimeError on failure."""
    search = api_get(
        "/search/issues?q=type:pr+author:{}+is:merged&per_page=1".format(username)
    )
    merged_prs = search.get("total_count")
    if merged_prs is None:
        raise RuntimeError("Search API response has no total_count: {}".format(search))

    user = api_get("/users/{}".format(username))
    for key in ("followers", "following", "public_repos"):
        if key not in user:
            raise RuntimeError("Users API response has no {}: {}".format(key, user))

    repos = api_get("/users/{}/repos?per_page=100".format(username))
    total_stars = sum(repo.get("stargazers_count", 0) for repo in repos)

    return {
        "merged_prs": merged_prs,
        "followers": user["followers"],
        "following": user["following"],
        "public_repos": user["public_repos"],
        "total_stars": total_stars,
    }


def render_stats(stats, when):
    """Render the markdown lines that go between the STATS markers."""
    lines = [
        "",
        "| Metric | Count |",
        "| --- | --- |",
        "| Merged pull requests | {} |".format(stats["merged_prs"]),
        "| Followers | {} |".format(stats["followers"]),
        "| Following | {} |".format(stats["following"]),
        "| Public repositories | {} |".format(stats["public_repos"]),
        "| Total stars across public repos | {} |".format(stats["total_stars"]),
        "",
        "_Live data from the GitHub API, last updated {} (UTC)._".format(when),
        "",
    ]
    return "\n".join(lines)


def main():
    if not TOKEN:
        print("warning: GITHUB_TOKEN not set, calling the API unauthenticated", file=sys.stderr)

    try:
        stats = fetch_stats(USERNAME)
    except RuntimeError as exc:
        print("error: {}".format(exc), file=sys.stderr)
        return 1

    when = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    new_section = render_stats(stats, when)

    try:
        with open(README_PATH, encoding="utf-8") as f:
            readme = f.read()
    except OSError as exc:
        print("error: cannot read {}: {}".format(README_PATH, exc), file=sys.stderr)
        return 1

    start = readme.find(START_MARKER)
    end = readme.find(END_MARKER)
    if start == -1 or end == -1 or end <= start:
        print(
            "error: {} is missing the STATS markers, leaving it unchanged".format(
                README_PATH
            ),
            file=sys.stderr,
        )
        return 1

    old_section = readme[start + len(START_MARKER):end]
    if old_section == new_section:
        print("no change: stats are already up to date")
        return 0

    updated = readme[: start + len(START_MARKER)] + new_section + readme[end:]
    try:
        with open(README_PATH, "w", encoding="utf-8") as f:
            f.write(updated)
    except OSError as exc:
        print("error: cannot write {}: {}".format(README_PATH, exc), file=sys.stderr)
        return 1

    print(
        "updated {}: merged PRs={}, followers={}, following={}, "
        "public repos={}, total stars={} (as of {})".format(
            README_PATH,
            stats["merged_prs"],
            stats["followers"],
            stats["following"],
            stats["public_repos"],
            stats["total_stars"],
            when,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
