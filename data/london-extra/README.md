# London results

This snapshot covers 32 PlayFiveASide competitions and two Leisure Leagues divisions. It includes league and cup games. Dates and results are those shown on the linked pages on collection, including dates where a team was listed more than once. Pages can roll over to a new season. The collection is incomplete.

Each match in fixtures.json contains ISO date, home team, home goals, away goals, away team and a zero-based index into that competition’s sources. Each source is a public team results page. The importer omits player and scorer details. Formats follow the organiser’s competition or venue listings. Team IDs identify a name within a competition only.

We excluded fixtures after 22 December 2026, unconfirmed 0–0 placeholders, vacancies, points matches, exact 8–0 scores and their reversals. We also excluded 5–0 scores in Leisure Leagues as possible walkovers. We checked for repeat combinations of date and opponents across the two results views before rating. The Acton league lists two scored games for Last Legs at the same time on 13 October 2026. Both have distinct opponents and scoring events. Treat kickoff times as unreliable.

Run python tools/london_extra.py from the repository root to rebuild comparison.json from the checked snapshot. Run node tools/test_record_ratings.cjs to verify totals and ratings. Keep team IDs stable by preserving the initial order when extending an existing competition. The London directory includes these competitions irrespective of connectivity. Ratings across unconnected groups have separate baselines.
