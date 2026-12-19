# Arthurian and Southern Amateur League archive

Scope: 2020/21 onwards. First partial snapshot assembled 19 December 2026. It is not a complete results feed.

| Data source | Seasons | Rated results | Method |
|---|---|---:|---|
| [SAL dated list](https://www.southernamateurleague.co.uk/2020-2040/sal-2023-2024) | 2023/24 | 1,385 | Chronological Elo and static strength |
| [SAL score grids](https://www.southernamateurleague.co.uk/2020-2040/sal-2024-2025) | 2024/25 | 1,389 | Static strength only |
| [FCHD Arthurian annual](https://www.fchd.info/lghist/2022-23_Arthurian.pdf) | 2022/23 | 482 | Static strength only |
| [Arthur Dunn Cup](https://www.arthurianleague.co.uk/2023-24-old-reptonians.html) | 2020/21–2026/27 | 168 | Dated scores |
| [Recent league results](https://www.ohafc.com/results/) | 2023/24–2026/27 (club-centred sample) | 190 | Dated scores |
| [Recent additional cups](https://www.arthurianleague.co.uk/junior-league-cup.html) | 2023/24–2026/27 (partial) | 31 | Dated scores |
| Total | Partial historical coverage | 3,645 | Not cross-provider deduplicated |

The SAL list stops partway through April; 2020/21–2022/23 pages were checked and had standings but no fixture-score lists. No games are inferred from standings. The Arthurian archive is incomplete, especially recent and pre-2022/23 league seasons. Recent results are principally Old Harrovians scores supplemented by selected independent match reports and official Junior League Cup, David Woolcott Trophy and veterans cup/plate scores. The latest recorded league fixtures are 12 December 2026. Only confirmed numeric scores are included; duplicate contemporary reports and previously imported Dunn Cup games are not counted again. The recent connected pool uses recorded open-age results from 2023/24 onwards, including Dunn Cup results, excluding veterans. It is not a complete current league ranking. FA Full-Time restricts unlicensed bulk scraping; obtain authorised results exports or data permission before additional collection. [FA feed guidance](https://grassrootstechnology.thefa.com/support/solutions/articles/48001158072-embedding-league-tables-fixtures-tables-full-time-feeds-).

Only derived ratings and source links are published, not the raw fixture database or player data. Source acknowledgement: Football Club History Database (F.C.H.D.), Southern Amateur League and Arthurian League. Date-less grids use regularised paired comparison with a normal prior SD 200 centred at 1500. Dated results use W/D/L, Elo K=32 with deterministic name-based within-day ordering. Ratings reset by season/competition. Open-age SAL league-and-cup and Arthurian league-and-cup connected pools link divisions through actual ties; disconnected components are independent. Veteran games are excluded from the pooled SAL view. Team names are matched exactly within a provider except reserve→II in FCHD and the explicit KCS abbreviation. Club identity needs further review; do not link small-sided and full-size football. Penalty shootouts are draws, numeric 8–0 is not presumed a walkover in full-size football, and marked or nonnumeric outcomes are skipped.

Reproduction: save the exact source pages in the JSON. SAL pages must be named sal-2023-2024.html and sal-2024-2025.html; cup pages arthurian-cup-YYYY-YY.html. Convert the FCHD annual using pdftotext -layout INPUT.pdf arthurian-2022-23.txt. With Python and lxml installed, run from project root:

    python tools/amateur_archive.py path/to/source_files data/amateur-ratings.json path/to/recent.csv
    python -m unittest discover -s tools -p test_amateur_archive.py

The importer runs offline and fails on inconsistent grid widths. No automated requests to FA Full-Time. Open amateur.html in the local static server and test competition, division, ranking mode, search, and source links. Combined pools repeat results already counted in the archive total.


Optional recent.csv contains locally transcribed score facts (date, competition, home, away, home_goals, away_goals, source). The parser validates dates, competition and duplicate score consistency. Omitting it recreates the original archival coverage. Source URLs are embedded in the derived dataset; only derived ratings are published. Explicit Old Harrovians XI, KCS, Bradfieldians II, Johnians II and Westminster veterans aliases were resolved at transcription.
