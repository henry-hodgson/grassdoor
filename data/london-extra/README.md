# London results

This snapshot covers 42 PlayFiveASide competitions and two Leisure Leagues divisions. It includes league and cup games. Dates and results are those shown on the linked pages on collection, including dates where a team was listed more than once. Pages can roll over to a new season. The collection is incomplete.

Each match in fixtures.json contains ISO date, home team, home goals, away goals, away team and a zero-based index into that competition’s sources. Each source is a public team results page. The importer omits player and scorer details. Formats follow the organiser’s competition or venue listings. Team IDs identify a name within a competition only.

We excluded fixtures after 22 December 2026, unconfirmed 0–0 placeholders, vacancies, points matches, exact 8–0 scores and their reversals. We also excluded 5–0 scores in Leisure Leagues as possible walkovers. We checked for repeat combinations of date and opponents across the two results views before rating. The Acton league lists two scored games for Last Legs at the same time on 13 October 2026. Both have distinct opponents and scoring events. Treat kickoff times as unreliable.

Run python tools/london_extra.py from the repository root to rebuild comparison.json from the checked snapshot. Run node tools/test_record_ratings.cjs to verify totals and ratings. Keep team IDs stable by preserving the initial order when extending an existing competition. The London directory includes these competitions irrespective of connectivity. Ratings across unconnected groups have separate baselines.

The Zones 1–3 expansion adds 203 scored games across eleven competitions, including the existing Stockwell Wednesday league. The ten additional listings include two with unconfirmed format, Borough Monday 4G and London Bridge Tuesday Premiership 4G. They have local ratings only. We used the dated Thursday Championship snapshot for London Bridge because later team labels differed for identical fixtures. Three Euston Tuesday 5–0 or 0–5 entries involving sides already playing on those dates were excluded as potential administrative awards.

Run node tools/check_power.cjs to measure how well other clubs’ transfers explain a held-out club’s change in estimated strength. This is a retrospective check of league offsets with local ratings held fixed. It excludes moves where removing the club disconnects the two leagues. Errors are absolute Elo points per move, with a zero adjustment as the baseline.
