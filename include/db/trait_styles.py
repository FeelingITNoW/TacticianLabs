"""Fill traits.styles from the styles Riot reports in matches.

CommunityDragon is the source of each tier's style (bronze, silver, ...) but only has a
set once it is published, which lags the set going live. Every active trait in a match
payload carries the `style` it showed in game, and the ingest stores it in
participant_traits.style, so a trait with no styles gets them from its recent boards:
the most common style at each tier, and for a tier never seen, the tier below's.
Traits that already have styles are never touched.

Usage:
    PYTHONPATH=include python -m db.trait_styles
"""

from dotenv import load_dotenv
from google.cloud import bigquery

from db.bq import make_client, run_query, table_ref

# Riot's `style` codes in participant_traits. They differ from CommunityDragon's (see
# seed_reference_data.TRAIT_STYLES): checked against Set 18, whose styles both sources have.
RIOT_TRAIT_STYLES = {1: "bronze", 2: "silver", 3: "unique", 4: "gold", 5: "prismatic"}

# How far back to read; the partition filter keeps the scan to a few days of boards
WINDOW_DAYS = 30


def fill_trait_styles_sql(client: bigquery.Client) -> str:
    cases = " ".join(f"WHEN {code} THEN '{name}'" for code, name in RIOT_TRAIT_STYLES.items())
    return f"""
UPDATE `{table_ref(client, 'traits')}` AS t
SET styles = s.styles
FROM (
  WITH seen AS (
    SELECT trait, tier_current AS tier, MAX(tier_total) AS total,
           APPROX_TOP_COUNT(style, 1)[OFFSET(0)].value AS style
    FROM `{table_ref(client, 'participant_traits')}`
    WHERE played_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL {WINDOW_DAYS} DAY)
      AND tier_current > 0 AND style > 0
    GROUP BY trait, tier_current
  ), totals AS (
    SELECT trait, MAX(total) AS total FROM seen GROUP BY trait
  ), filled AS (
    SELECT g.trait, g.tier,
           LAST_VALUE(seen.style IGNORE NULLS) OVER (PARTITION BY g.trait ORDER BY g.tier) AS style
    FROM (SELECT trait, tier FROM totals, UNNEST(GENERATE_ARRAY(1, total)) AS tier) AS g
    LEFT JOIN seen ON seen.trait = g.trait AND seen.tier = g.tier
  )
  SELECT trait, ARRAY_AGG(CASE style {cases} ELSE 'bronze' END ORDER BY tier) AS styles
  FROM filled GROUP BY trait
) AS s
WHERE t.api_name = s.trait AND ARRAY_LENGTH(t.styles) = 0;"""


def fill_trait_styles(client: bigquery.Client) -> None:
    run_query(client, fill_trait_styles_sql(client))


if __name__ == "__main__":
    load_dotenv()
    fill_trait_styles(make_client())
    print("Done.")
