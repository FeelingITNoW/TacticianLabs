"""
Populate the champions, traits, and items reference tables for every set in SETS.

Rows are keyed on Riot's api name (e.g. DA_ArchangelsStaff), which match payloads
use and which stays the same across patches. Each run adds new rows and updates
existing ones, and never deletes, so names still resolve for older patches' stats.
It then refreshes the names, costs and item counts stored on the match tables
(db.reference_names).
Source: one folder per set in db/reference_data/ (set18 is Data Dragon 16.19.1, set19 is
16.24.1) holding the Data Dragon tft-*.json files and, once CommunityDragon has published
the set, cdragon.json (from db.fetch_cdragon) for trait styles, and for champion icons where
Data Dragon has none (it has had a square `image.icon` since Set 19). Older
sets stay, since Data Dragon drops them and their matches still need names.

Usage:
    PYTHONPATH=include python -m db.seed_reference_data
"""

import json
from pathlib import Path
from typing import NamedTuple

from dotenv import load_dotenv
from google.cloud import bigquery

from db.bq import column_names, make_client, run_query, staged, table_ref
from db.reference_names import backfill_names
from db.trait_styles import fill_trait_styles

REFERENCE_DIR = Path(__file__).parent / "reference_data"

DDRAGON_CDN = "https://ddragon.leagueoflegends.com/cdn/"

# CommunityDragon's trait `style` codes, in game order of strength
TRAIT_STYLES = {1: "bronze", 3: "silver", 4: "unique", 5: "gold", 6: "prismatic"}



class SetSource(NamedTuple):
    prefixes: tuple[str, ...]
    # The Data Dragon release the set's files came from, which is the CDN path its images
    # are under. The files' own `version` can't be used: from Set 19.1 it is the TFT patch
    # number ("19.1.0"), which isn't a CDN path.
    release: str


# Each set's source, oldest first so the newest set wins a repeated api name.
# Since set 18 api names start with "DA_" (e.g. DA_18_KhaZix, DA_Alistar19, DA_ArchangelsStaff);
# set 19 also has a couple of "TFT_" emblems and consumables.
SETS = {
    18: SetSource(("DA_",), "16.19.1"),
    19: SetSource(("DA_", "TFT_Emblem_", "TFT_Consumable_"), "16.24.1"),
}


def set_dir(tft_set: int) -> Path:
    return REFERENCE_DIR / f"set{tft_set}"


def _entries(tft_set: int, filename: str) -> list[dict]:
    """The set's entries from a Data Dragon file. `image` is the full icon's URL (None when
    the file has none) and `icon`, for champions, the square icon's (None before Set 19)."""
    source = SETS[tft_set]
    with open(set_dir(tft_set) / filename) as f:
        data = json.load(f)
    return sorted(
        (
            {
                **v,
                "image": _image_path(source.release, v["image"], "full"),
                "icon": _image_path(source.release, v["image"], "icon"),
            }
            for v in data["data"].values()
            if v["id"].startswith(source.prefixes)
            and v["name"]  # skip entries with empty display names
        ),
        key=lambda v: v["id"],
    )


def _image_path(release: str, image: dict, field: str) -> str | None:
    """The image's full Data Dragon URL, or None when the entry has no such file (Data Dragon
    leaves `full` empty when an image is unavailable). The file name can't be read from the
    api name (champions were e.g. TFT18_Xayah_splash_centered_8 and traits
    Trait_Icon_18_Adaptor), and the release is kept so old rows keep a working URL."""
    if not image.get(field):
        return None
    return f"{DDRAGON_CDN}{release}/img/{image['group']}/{image[field]}"


def _cdragon(tft_set: int) -> dict:
    """The set's CommunityDragon snapshot, empty until one has been fetched."""
    path = set_dir(tft_set) / "cdragon.json"
    if not path.exists():
        return {"champions": {}, "trait_styles": {}}
    return json.loads(path.read_text())


def trait_styles(codes: list[int | None]) -> list[str]:
    """Style names per breakpoint; a code we don't know falls back to bronze."""
    return [TRAIT_STYLES.get(code, "bronze") for code in codes]


def _load_champions(tft_set: int) -> list[dict]:
    # Data Dragon's champion art is a wide splash that crops badly. From Set 19 it also has a
    # square icon; for Set 18 CommunityDragon has the in-game square portrait. A unit with
    # neither keeps the splash.
    icons = _cdragon(tft_set)["champions"]
    return [
        {
            "api_name": v["id"],
            "name": v["name"],
            "cost": v.get("cost"),
            "image": v["icon"] or icons.get(v["id"]) or v["image"],
        }
        for v in _entries(tft_set, "tft-champion.json")
    ]


def _load_traits(tft_set: int) -> list[dict]:
    styles = _cdragon(tft_set)["trait_styles"]
    return [
        {
            "api_name": v["id"],
            "name": v["name"],
            "image": v["image"],
            "styles": trait_styles(styles.get(v["id"], [])),
        }
        for v in _entries(tft_set, "tft-trait.json")
    ]


# Items that are not gear: stat boosters, potions, consumables, chests, the two upgrade
# items and set 19's encores, quests, scrolls and salvager. Everything else that has no other
# category is a standard completed item.
MISC_MARKERS = (
    "Booster",
    "Potion",
    "Consumable",
    "LuckyItemChest",
    "MasterworkUpgrade",
    "Reforger",
    "Encore",
    "PrismaticQuestItem",
    "Heavenscale19_",
    "ScissorSalvager",
)


def item_type(api_name: str) -> str:
    """Kind of item, read from the api name since Data Dragon has no category field:
    artifact (DA_Artifact_*, DA_Item_Artifact_*), radiant (ends in Radiant), component
    (DA_Component_*), emblem (DA_18_Emblem*, *_Emblem*), misc (see MISC_MARKERS: boosters,
    potions, consumables, chests, Masterwork Upgrade, Reforger and the like), else completed (the standard completed items and the
    Tactician's items)."""
    if "Artifact" in api_name:
        return "artifact"
    if api_name.endswith("Radiant"):
        return "radiant"
    if api_name.startswith("DA_Component_"):
        return "component"
    if api_name.startswith("DA_18_Emblem") or "_Emblem" in api_name:
        return "emblem"
    if any(marker in api_name for marker in MISC_MARKERS):
        return "misc"
    return "completed"


def _load_items(tft_set: int) -> list[dict]:
    return [
        {
            "api_name": v["id"],
            "name": v["name"],
            "item_type": item_type(v["id"]),
            "image": v["image"],
        }
        for v in _entries(tft_set, "tft-item.json")
    ]


def merge_reference_sql(client: bigquery.Client, table: str, staging_id: str) -> str:
    columns = column_names(client, table)
    updates = ", ".join(f"{c} = s.{c}" for c in columns if c != "api_name")
    return (
        f"MERGE `{table_ref(client, table)}` AS t USING `{staging_id}` AS s "
        "ON t.api_name = s.api_name\n"
        f"WHEN MATCHED THEN UPDATE SET {updates}\n"
        f"WHEN NOT MATCHED THEN INSERT ({', '.join(columns)}) "
        f"VALUES ({', '.join(f's.{c}' for c in columns)});"
    )


def seed_reference_data(client: bigquery.Client) -> None:
    for table, load in (
        ("champions", _load_champions),
        ("traits", _load_traits),
        ("items", _load_items),
    ):
        # A MERGE fails on a repeated key, so keep one row per api name
        rows = list({row["api_name"]: row for s in SETS for row in load(s)}.values())
        print(f"Seeding {len(rows)} {table} from sets {', '.join(map(str, SETS))}...")
        with staged(client, {table: rows}) as staging:
            run_query(client, merge_reference_sql(client, table, staging[table]))
    print("Filling trait styles from match data where CommunityDragon has none...")
    fill_trait_styles(client)
    print("Refreshing champion/item names and board summaries on the match tables...")
    backfill_names(client)


if __name__ == "__main__":
    load_dotenv()
    seed_reference_data(make_client())
    print("Done.")
