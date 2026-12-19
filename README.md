# Grassfloor

Grassfloor is a mobile-friendly London football pitch review and independent team ranking product.

## What it does

- Browse Oval Wednesday 7-a-side current and recorded peak team Elo rankings
- Search and filter London football pitches
- Compare format, facilities, dimensions, location and player ratings
- See typical price paid per team
- Browse pitch locations on an interactive Leaflet/OpenStreetMap map
- Read pitch-specific player reviews
- Submit structured reviews directly to Supabase
- Moderate new reviews before publishing them
- Track pitch views and outbound booking intent
- Support venue-level booking URLs and richer pitch facilities
- Continue rendering fallback pitch data if Supabase is temporarily unavailable

## Data architecture

The operational app uses:

- `public.dim_pitches` for pitch metadata
- `public.fct_reviews` for player reviews

Run the SQL files in `supabase/` in date order. The October 2026 migration adds data-quality constraints, indexes and a `warehouse` analytics schema with pitch, area and monthly marts.

See `docs/data-platform.md` for the warehouse model and `docs/trust-and-growth.md` for venues, moderation, product analytics and the account-ready schema.

## Security

Recommended MVP permissions:

- `dim_pitches`: public SELECT only
- `fct_reviews`: public SELECT + INSERT only
- no public UPDATE or DELETE
- warehouse/admin access restricted to trusted roles

The browser contains only the Supabase publishable key. Never put a Supabase service-role key in frontend code.

## Map

The frontend uses Leaflet with OpenStreetMap tiles. Pitches with valid latitude and longitude appear automatically, so no map API secret is required.

## Run locally

```bash
python3 -m http.server 8000
```

Then open `http://localhost:8000`.

## Team rankings

The Oval pilot uses a versioned static derived-rating snapshot in `data/oval-ratings.json`. See `docs/rankings.md` for coverage, limitations and the historical backfill workflow. No database migration or service credentials are required.

### Powerleague archive

Vauxhall Wednesday 7-a-side: 17 public seasons, 11 December 2019–16 December 2026. 1,474 fixture rows, 1,250 rated, 6 vacancies and 218 presumed administrative scores (0–0, 5–0, 8–0, 10–0 and reversals). There is an apparent archive gap February–June 2022; some excluded scores could be genuine. Exact names are linked within this competition, not across providers; local Elo starts at 1500 with K=32. The dated match log, including exclusions and per-season source links, is `data/powerleague/vauxhall-wednesday-fixtures.json`; the original 2026 pilot log remains `data/powerleague/fixtures.json`. Both contribute to `data/powerleague/comparison.json`.
