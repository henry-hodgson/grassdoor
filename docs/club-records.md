# Historical club records

The Club records page is an independent, derived snapshot of the available archives, not a full historical ledger or a live service. Updated 2026-12-19.

| Source | Coverage | Team appearances | Available measures |
|---|---|---:|---|
| Southern Amateur League | 2020/21–2024/25 league tables; 2023/24 recorded cups | 13,844 | P/W/D/L/GF/GA |
| Arthurian League | 2020/21–2022/23 tables; 2020/21–2026/27 recorded Dunn Cup; 2023/24–2026/27 partial additional scores | 3,038 | P/W/D/L/GF/GA |
| PlayFootball | Audited opponent pair snapshot, 10,597 games | 21,194 | P/W/D/L |
| PlayFiveASide | 100 Vauxhall archived games | 200 | P/W/D/L/GF/GA |
| London 5-a-side | Existing snapshot, 8,406 rated games | 16,812 | P |
| Football567 | Existing Clapham snapshot, 579 rated games | 1,158 | P |

The SAL league table columns are taken as published; some divisions have unequal summed GF/GA or wins/losses, so do not interpret an aggregate of table appearances as a verified unique match count. The 2020/21 season was disrupted. Only the 2023/24 scored cup archive is additional to SAL standings; 2023/24 and 2024/25 league score archives are not added a second time. Arthurian FCHD tables are the league source, official Dunn Cup pages are the original cup source. Recent scores add 190 league games and 31 other cup matches (442 team appearances); this is an incomplete club-centred sample, with source links per aggregate. A penalty shoot-out is not counted as goals; a tied score before penalties counts as a draw. Existing archived small-sided walkover exclusions are retained. Source links appear on the page. No FA Full-Time bulk extraction or estimated scores.

The default club view adds distinct XIs within the amateur sources by explicit ordinal/Roman/veterans suffixes. Team mode preserves each named XI. Names from different providers and formats are never automatically merged. Small-sided teams use exact known provider IDs (London 5-a-side exact source ID sets); West Jam and AFC Jest Wam share a user-confirmed identity. Ambiguous historical name changes can remain separate. A club record is a sum of recorded team appearances, not unique club fixtures. Different sources have different date ranges and may overlap; never use the total as a distinct fixture count.

## Refresh

Run `python tools/club_records.py ARCHIVE_DIR RECORD_INPUT_DIR data/club-records.json path/to/recent.csv` with lxml installed. There are no network requests. Use authorised local archive copies: SAL pages named `sal-YYYY-YYYY.html`, official Arthur Dunn Cup pages named `arthurian-cup-YYYY-YY.html`, and FCHD historical league tables in RECORD_INPUT_DIR as `arthur2021.htm`, `arthur2022.htm`, `arthur2023.htm`. Additional inputs: `pairs.json` and `playfootball.json` (the audited snapshot from the same branch/checkpoint), `vauxhall.json`, `london5.json` (comparison snapshot), `clapham.json` (Clapham ratings). The snapshot date and explicit seasons in the script should be reviewed when refreshing.

The dataset dictionary-encodes repeated string fields, uses null for unavailable statistics and stores source indices. The frontend aggregates only the filtered records; unavailable metrics propagate as null, not zero. Metrics with zero appearances are not divided by zero. CSV exports the selected records, including blanks for unavailable metrics. Source files themselves are not redistributed.

