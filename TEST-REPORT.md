# Test report — profile-stats-action

Date: 2026-12-11. All tests run on this machine against the live public
GitHub API. No token or credential was used anywhere. Nothing was committed,
pushed or written to any GitHub repo.

## Real API data observed (curl, no token)

Search API `type:pr author:MASHHOOD2019 is:merged` returned
`total_count: 4`:

- msa-veloce-rent-a-car #1 — Fix fleet photos: use local images instead of broken links
- watchdog #1 — Keep the checker thread alive when one site fails
- aict-portfolio #2 — Fix contact email typo
- MASHHOOD2019 #1 — Dashboard profile redesign (navy + animations)

Users API `/users/MASHHOOD2019`: followers 3, following 10, public repos 20.

Repos API `/users/MASHHOOD2019/repos?per_page=100`: 20 repos returned,
total stars summed from `stargazers_count` = 0 (no repo has any stars yet).

These are the numbers now in the README's STATS section, labelled with the
date 2026-12-11.

## Tests run and results

1. **Syntax** — `python3 -m py_compile update_stats.py`: passed.
2. **YAML** — `yaml.safe_load` on `action.yml` and
   `.github/workflows/update-stats.yml`: both parse cleanly.
3. **Script corrects wrong numbers (test A)** — a copy of the README with
   merged PRs set to 99, followers to 42 and the date to 2020-01-01 was
   corrected by the script to the real API values (4 / 3 / 10 / 20 / 0,
   dated 2026-12-11). Exit code 0.
4. **Idempotent (test B)** — running the script a second time on the
   corrected copy printed "no change: stats are already up to date",
   exit 0, and the file's md5 was identical before and after.
5. **API failure path (test C)** — with `GITHUB_API_URL` pointed at a
   non-existent path, the script exited 1 with a clear HTTP 404 error
   and left the README byte-identical (same md5). Nothing was written.
6. **Missing markers (test D)** — a file without the STATS markers made
   the script exit 1 and leave the file untouched.
7. **Real README (test E)** — running the script against the delivered
   `README.md` printed "no change" and exited 0, proving the STATS
   section in the repo README matches the script's output exactly.
8. **Banned words / secrets scan** — `grep` for the four banned terms
   and for token patterns across all files: clean. The script reads
   `GITHUB_TOKEN` from the environment only and never writes it anywhere.

## What was NOT verified

- **The workflow has never run on GitHub.** No repo was created and no
  Action was executed. The schedule trigger, checkout, `uses: ./`,
  `setup-python` inside the composite action, the token hand-off and the
  commit-back step are standard patterns but untested in a live Actions
  run. The first real proof is the first scheduled/manual run after the
  repo is created.
- **The Developer Program registration itself.** Joining the program is a
  separate step for the account owner after the repo exists; it was not
  attempted here.
- **Rate limits under the token.** All live calls here were
  unauthenticated and stayed well inside the public limits. Authenticated
  behaviour in Actions is expected to be better, not worse, but was not
  observed.
