# profile-stats-action

A GitHub Action that counts a user's merged pull requests, followers and
total stars through the live GitHub API and writes the real numbers into
this README. It runs nightly and on manual trigger. Nothing is hardcoded:
every number below comes from the API at run time.

## Live stats

<!-- STATS:START -->
| Metric | Count |
| --- | --- |
| Merged pull requests | 11 |
| Followers | 8 |
| Following | 13 |
| Public repositories | 23 |
| Total stars across public repos | 1 |

_Live data from the GitHub API, last updated 2026-12-17 (UTC)._
<!-- STATS:END -->

## How it works

`update_stats.py` (Python 3, standard library only, no dependencies) makes
three read-only calls to the GitHub API:

1. **Merged pull requests** — Search API:
   `GET /search/issues?q=type:pr+author:MASHHOOD2019+is:merged`, using the
   `total_count` from the response. This counts merged PRs in the user's
   own public repos and in other public repos.
2. **Followers / following / public repos** — Users API:
   `GET /users/MASHHOOD2019`.
3. **Total stars** — Repos API: `GET /users/MASHHOOD2019/repos?per_page=100`,
   paginated through every page, summing `stargazers_count`.

It then replaces the content between the `<!-- STATS:START -->` and
`<!-- STATS:END -->` markers in `README.md` with the fresh numbers and the
run date. If any API call fails, it exits non-zero and changes nothing.
If the numbers are unchanged, it writes nothing, so the workflow makes no
empty commit.

## The Action

`action.yml` is a composite action. It takes three inputs:

| Input | Default | What it is |
| --- | --- | --- |
| `github-token` | (empty) | Token for the API calls. Pass `${{ secrets.GITHUB_TOKEN }}` from the workflow. |
| `username` | `MASHHOOD2019` | The GitHub username to report on. |
| `readme-path` | `README.md` | Path to the README to update, relative to the repo root. |

## The workflow

`.github/workflows/update-stats.yml` runs the action on the repo itself:

- **Schedule:** nightly at 02:00 UTC (`0 2 * * *`).
- **Manual:** `workflow_dispatch` from the Actions tab.
- It checks out the repo, runs the action, and commits the README back
  only when the numbers changed. It needs `contents: write` permission,
  which is set in the workflow file.

## Setup

There is nothing to set up beyond the workflow file. The token is the
automatic `GITHUB_TOKEN` provided by GitHub Actions; no secret needs to be
created and no token is stored anywhere in this repo. To use this action
in another repo, copy `action.yml` and `update_stats.py` there and call it
with `uses: ./` (same repo) or `uses: <owner>/<repo>@<ref>` (another repo).

## Honest limits

- The numbers are a snapshot, refreshed nightly. They are not live on
  every page view.
- Stars count public repos only. Private repos are not visible to these
  API calls.
- The Search API count is GitHub's own `total_count`. If GitHub's search
  index lags, the merged-PR count can lag with it.
- Running the script locally without `GITHUB_TOKEN` works but uses the
  unauthenticated rate limit (60 requests per hour for the core API,
  10 per minute for search). In GitHub Actions the token is always set.
- This action reports counts only. It does not award, check or display
  GitHub achievements.
