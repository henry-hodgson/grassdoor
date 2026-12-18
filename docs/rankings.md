# Grassfloor team rankings

The Oval Wednesday 7-a-side snapshot covers 9 December 2020 to 16 December 2026. It contains 1,461 rated matches in 21 seasons, 39 teams and 14 current members. The first season is partial (five Premier League results including 15 March 2021). Both divisions are represented from 2021. The 2026 season 3 snapshot is in progress.

## Reproduction

Use PlayFootball league 3786 and the [standings](https://portal.playfootball.net/Leagues/Standings?LeagueId=3786&SeasonId=187&DivisionId=15247) results tables. Replace SeasonId and DivisionId with the values below. In each row the IDs are season, Premier League, Championship.

```text
2020   158/11843/-
2021   164/11934/11935 166/12226/12227 167/12411/12412
2022   169/12598/12599 170/12794/12795 171/12964/12965 172/13156/13157
2023   174/13384/13385 175/13569/13570 176/13846/13847
2024   180/14042/14043 181/14237/14238 182/14460/14461 183/14640/14641
2025   185/14878/14879 186/15068/15069 187/15247/15248
2026   190/15486/15487 191/16660/16661 192/16866/16867
```

Use scored matches only. Deduplicate by scoreboard fixture ID. Of 1,660 scored rows, six were duplicates and 41 additional matches involved advertised vacancies. Preserve the pilot exclusion of apparent forfeit 680638. Exclude 151 exact 8–0 or 0–8 results from the 1,612 otherwise eligible matches.

Use provider team IDs for identity and retain West Jam as an alias of AFC Jest Wam. Replay by date and kickoff from 1500 with K=32, standard 400-point Elo scale and win/draw/loss only. Keep full precision until display or export. Peak includes the starting value. Record the first date of a new peak and the last rating of each played month. Teams with fewer than ten matches are provisional. Use membership of season 192 for active status and last rated division for former teams.

Ball Bashers FC (45719) have 79 rated matches with a peak of 1746.84 on 12 November 2025.

## Walkover rule for every league

Before updating either team, skip the entire fixture if (homeGoals === 8 && awayGoals === 0) || (homeGoals === 0 && awayGoals === 8). Parse numeric goals first. This is a scoring convention, not a provider-confirmed forfeit. Do not exclude 8–1, 9–0, 9–1 or 0–0 on this basis. Keep other exclusions in place. Never count a skipped fixture toward games played, provisional status, first/last dates, monthly history, or peak ratings. Omit teams without rated matches. Always replay from the beginning. Keep raw source scores intact.

Count these skips once per otherwise eligible fixture in excludedEightNil. The four snapshots total 2,852 rated games after 287 exclusions. Oval and Elephant & Castle each have two former teams with no remaining games. Recheck other administrative scores when evidence becomes available.

## Future updates

Use stable competition and team IDs, verified aliases, provider fixture IDs and source URLs; ingest only completed genuine matches, deduplicate, replay all results in chronological order (deterministic ordering for same-day games), and regenerate every rating and peak. Use actual date-based monthly history and current league membership from verified standings. Recalculate from the earliest available date rather than appending earlier games to existing ratings. The JSON contract is competition metadata plus teams with id, name, aliases, active, division, elo, peak, matches, lastRated and history [{month,rating}]. Update coverage copy and SEO descriptions when adding new periods or venues. Store permissioned raw fixtures separately from the public snapshot. Keep the legacy database score column and analytics session key unchanged for compatibility; user-facing brand is Grassfloor.

## Smoke test
Run python3 -m http.server 8000. Open index.html and rankings.html. Check navigation on each page, search West Jam, team profile deep links, division filters, active vs former teams, current and peak order, mobile layout and fetch failure. No new database migration is needed.

## Marlborough Sports Garden Monday 5-a-side

The separate snapshot in `data/marlborough-ratings.json` covers 3 November 2025 through 14 December 2026. Four shared season IDs cover eight PlayFootball tables. Match teams by provider ID within Marlborough, preserving ratings across the early and regular competitions. Club IDs 48410 and 48408 continued in the current league after the early competition ended. Use only the nine teams in division 16880 as active.

| Season ID | Monday (4004) | Early (4003) |
| --- | --- | --- |
| 185 | 15273 | 15272 |
| 190 | 15485 | 15393 |
| 191 | 16704 | 16621 |
| 192 | 16880 | 16766 |

Of 269 unique scored fixtures, four involved advertised vacancies. Of the remaining 265 games, exclude 32 under the 8–0 rule and rate 233 chronologically. Do not import other venues from team profiles. Use the first rated match date as the entry date when the starting rating remains the peak.

## Clapham Junction Tuesday 6-a-side

[Football567 league 1009](https://www.football567.com/league/1009/Clapham-Junction-4G-6-a-side-Football-on-Tuesdays/fixtures) supplies the current 12-team roster and five results on 8 December 2026. Follow Team Fixtures & Results from each club profile and use the season links. Identify opponents by provider team ID and deduplicate by match ID across both teams. Include scored divisional games. Only publish the derived snapshot. Apply the same Elo method as Oval with a separate pool.

| Season ID | First rated date | Results |
| --- | --- | --- |
| 1425 | 2024-08-06 | 96 |
| 1439 | 2025-01-07 | 96 |
| 1465 | 2025-05-20 | 96 |
| 1482 | 2025-09-30 | 96 |
| 1501 | 2026-03-03 | 95 |
| 1517 | 2026-07-28 | 96 |
| 1532 | 2026-12-08 | 5 |

Season labels can differ from calendar years. Check the weekday and month across year boundaries. Spring 2026 has 15 scored games each for Wet Ass Pukki and Average Joes. No additional score was inferred. Older season records are partial and excluded pending reconciliation. The season counts above precede filtering. One 8–0 result on 14 October 2025 was excluded, leaving 579 rated matches across 20 teams. Guance di Clapham reached 1733.85 on 27 October 2026.

## Elephant & Castle Thursday archive

The public snapshot in `data/elephant-ratings.json` covers 22 April 2021 to 17 October 2024. All 40 rated teams are archived. Last Elo ranks each team's final recorded rating, even when their last games were in different seasons. League ratings remain independent. The user identified West Jam FC (44810) and AFC Jest Wam (46397) as the same team. Link the profiles without combining results or transferring Elo between competitions.

PlayFootball league 3792 uses the following season/division IDs. Use its [standings](https://portal.playfootball.net/Leagues/Standings?LeagueId=3792&SeasonId=180&DivisionId=13909) and team profile links.

| Year | Season/division IDs |
| --- | --- |
| 2021 | 164/11954, 166/12202, 166/12295, 167/12326 |
| 2022 | 169/12554, 170/12817, 171/13042 |
| 2023 | 174/13291, 175/13541, 175/0, 176/13684, 177/13758 |
| 2024 | 180/13909, 181/14175, 182/0, 183/14434 |

Of 768 scored rows, 28 repeated a match ID. Exclude 58 unique games with advertised vacancies or Market Road placeholder slots. Exclude 103 exact 8–0 or 0–8 results from 682 games, leaving 579 rated matches. Replay by date, kickoff and ID. Some seasons are partial.

West Jam FC played 34 rated games, peaking at 1683.37 on 13 June 2024. Their final rated match was 18 July 2024. All ten 8–0 or 0–8 results, including the last five losses, are excluded.

## Cross-league comparison

The separate compare.html view reads the latest derived snapshot on grassfloor/playfootball-archive with a bundled fallback. Existing league pages remain independent. The PlayFootball directory, documented pilot tables and indexed public standings, fixture and statistics links in tools/playfootball/archive-links.json define coverage. The portal excludes team profiles from automated collection. When those rules prevent profile discovery the importer skips those pages. Holding tables supply no ratings. Unlinked, missing or unscored matches cannot be reconstructed. PlayFootball 4003 and 4004 have separate league IDs here. Football567 uses a different provider and is outside this import.

Run python3 -m unittest discover -s tools/playfootball, then python3 tools/playfootball/import_results.py and python3 tools/playfootball/compare.py. For a fresh snapshot set GRASSFLOOR_CACHE to a new directory and change the Actions cache prefix when refreshing. The default cache resumes the same import. Only derived snapshots and references to public tables are committed. Add further public tables to archive-links.json using a LeagueId/SeasonId/DivisionId key and the source link as its value. The Actions cache contains public team results reduced to outcomes, IDs, dates, kickoff and team names. It is temporary. No raw profile pages or player data are saved.

Identity uses TeamId plus the confirmed 44810 and 46397 pairing. Names are Unicode normalised with case and whitespace folded. Distinct IDs can be linked when league histories differ and their observed date ranges do not overlap. Review inferred links as new results may change them. The travelling rating replays every game in a format in date, kickoff and match ID order. Entry and exit are snapshots at a team's first and last match in a league.

## Estimated strength and matched transfers

For each team, fit a constant Elo to the outcomes in its sample. Use win = 1, draw = 0.5 and loss = 0. For strength S and pre-match local opponent Elo R, the expected score is 1 / (1 + 10^((R − S) / 400)). Maximise fractional Bernoulli log likelihood with a normal prior centred at 1500 with standard deviation 200. Give games against opponents with fewer than ten previous matches half weight. The prior stabilises short samples and keeps perfect records finite. The original Monday leaderboard pools both Marlborough sessions. The comparison view keeps their LeagueIds separate.

Confidence is a heuristic based on the sum of 4 × weight × p × (1 − p), where p is the fitted expected score. Each evenly matched game against an established team contributes one. Below 10 is low, 10 to under 30 is medium and 30 or more is high. These choices have not been calibrated as probabilities. Repeated opponents and changes of squad can make apparent precision misleading.

The full-history estimate describes the performance over recorded games. It cannot predict where the team would have finished. For transfers, take the smaller game count and use that many matches immediately before and after the move. An optional ten-game cap enables the shorter comparison. One direct transfer with a confirmed identity, non-overlapping dates, a gap of at most 180 days and ten results on each side is sufficient. For leagues A and B, the implied strength of A relative to B is the median of each qualifying team's estimated strength in B minus its estimated strength in A. This assumes stable playing ability across the move. Mark one or two transfers as preliminary. With no qualifying transfers, show no estimate. These comparisons do not change recorded Elo. Reported reference points use 1500 in each game without downweighting. Local ratings are relative to each league. Differences in performance do not prove absolute league strength.

## London 5-a-side and cross-provider checks

The homepage and comparison page load data/london5/comparison.json. From the project root install beautifulsoup4==4.13.4 and run `python3 tools/playfootball/london5.py`. Use a fresh .grassfloor-cache/london5 directory to refresh scores. The importer starts from the public 5aside.org results selector, its league directory, saved season links and historical links found via team pages. Run again with a positive integer to check that many additional linked team histories around London Bridge and Bermondsey. Season discovery prioritises 2021 and 2022. Coverage is partial, especially for defunct competitions. A team's first and last games in the data may fall inside its actual spell.

We exclude 8–0 in either direction, byes and vacancies. We replay results with the PlayFootball calculation in a separate ID range. Numeric team and league IDs from different providers are unrelated. Historical league labels supply missing formats only when unambiguous.

The possible moves list compares PlayFootball, London 5-a-side and the single Football567 Clapham snapshot. It ignores case, extra spaces and common bracketed kit colours on 5aside.org. For each matching name we require a gap of 1 to 180 days between the last rated appearance anywhere with one provider and the first anywhere with the next. Review travel distance, team size, samples and namesakes. These suggestions do not transfer ratings or establish league strength.

## PlayFiveASide Vauxhall Thursday

Run `python3 tools/playfootball/vauxhall.py` to replay the dated snapshots in data/vauxhall/fixtures.json. Each entry lists the capture URL and the completed games as date, home team, home goals, away goals and away team. Exclude games on or after capture day to avoid scheduled 0–0 placeholders. The sample is incomplete and the 9–0 against Snails FC remains included under the exact 8–0 exclusion. Names supply local team identities. These synthetic IDs have no meaning outside this sample. West Jam's five observed games cannot establish a league gap to Elephant & Castle. The leagues also use different formats.
