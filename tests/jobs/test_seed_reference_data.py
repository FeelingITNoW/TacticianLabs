"""The reference seed reads the committed Data Dragon files, so check them directly."""

from db.seed_reference_data import (
    SETS,
    _load_champions,
    _load_items,
    _load_traits,
)


class TestSetEighteenReferenceData:
    def test_champions(self):
        champions = _load_champions(18)

        assert len(champions) == 74
        assert all(c["api_name"].startswith(SETS[18].prefixes) for c in champions)
        assert "DA_18_KhaZix" in {c["api_name"] for c in champions}

    def test_traits(self):
        traits = _load_traits(18)

        assert len(traits) == 36
        assert "DA_18_Brawler" in {t["api_name"] for t in traits}

    def test_items(self):
        items = _load_items(18)

        assert len(items) == 156
        assert {"DA_ArchangelsStaff", "DA_Component_RecurveBow"} <= {
            i["api_name"] for i in items
        }

    def test_item_types_come_from_the_api_name(self):
        from db.seed_reference_data import item_type

        assert item_type("DA_Artifact_Fishbones") == "artifact"
        assert item_type("DA_Item_Artifact_TalismanOfAscension") == "artifact"
        assert item_type("DA_BloodthirsterRadiant") == "radiant"
        assert item_type("DA_GargoyleStoneplate_Radiant") == "radiant"
        assert item_type("DA_Component_BFSword") == "component"
        assert item_type("DA_18_EmblemBrawler") == "emblem"
        assert item_type("DA_Bloodthirster") == "completed"
        assert item_type("DA_HealthBooster18") == "misc"
        assert item_type("DA_ManaPotion18") == "misc"
        assert item_type("DA_Consumable_ItemRemover") == "misc"
        assert item_type("DA_MasterworkUpgrade") == "misc"
        assert item_type("DA_Reforger") == "misc"
        # A chest that contains radiants, not a radiant itself
        assert item_type("DA_RadiantLuckyItemChest") == "misc"
        # A radiant potion is still a radiant
        assert item_type("DA_ManaPotion18_Radiant") == "radiant"

    def test_every_item_has_a_type_and_the_counts_match_the_data(self):
        from collections import Counter

        counts = Counter(i["item_type"] for i in _load_items(18))

        assert set(counts) == {
            "artifact",
            "radiant",
            "component",
            "emblem",
            "completed",
            "misc",
        }
        assert counts["component"] == 10
        assert counts["completed"] >= 30
        assert counts["misc"] >= 10
        assert counts["artifact"] >= 27
        assert counts["radiant"] >= 30

    def test_every_row_has_an_absolute_png_url(self):
        for rows in (_load_champions(18), _load_traits(18), _load_items(18)):
            for row in rows:
                assert row["image"].startswith("https://")
                assert row["image"].endswith(".png")

    def test_items_and_traits_use_versioned_data_dragon_urls(self):
        for rows, group in ((_load_traits(18), "tft-trait"), (_load_items(18), "tft-item")):
            for row in rows:
                assert row["image"].startswith(
                    f"https://ddragon.leagueoflegends.com/cdn/16.19.1/img/{group}/"
                )

    def test_champions_use_the_square_community_dragon_portrait(self):
        champion = next(c for c in _load_champions(18) if c["api_name"] == "DA_Gromp18_AP")

        assert champion["image"] == (
            "https://raw.communitydragon.org/16.19/game/assets/characters/"
            "tft18_gromp/tft18_gromp_square.png"
        )

    def test_every_champion_has_a_community_dragon_portrait(self):
        for champion in _load_champions(18):
            assert "raw.communitydragon.org" in champion["image"], champion["api_name"]

    def test_trait_images_are_read_from_the_data_not_the_api_name(self):
        trait = next(t for t in _load_traits(18) if t["api_name"] == "DA_18_Adaptor")

        assert trait["image"].endswith("Trait_Icon_18_Adaptor.TFT_Set18.png")

    def test_trait_styles_follow_the_breakpoints(self):
        traits = {t["api_name"]: t["styles"] for t in _load_traits(18)}

        assert traits["DA_18_Adaptor"] == ["bronze", "silver", "gold"]
        assert traits["DA_18_Elderwood"] == ["bronze", "silver", "gold", "gold", "prismatic"]
        assert traits["DA_DravenUniqueTrait18"] == ["unique"]

    def test_api_names_are_unique(self):
        for rows in (_load_champions(18), _load_traits(18), _load_items(18)):
            names = [r["api_name"] for r in rows]
            assert len(names) == len(set(names))


class TestSetNineteenReferenceData:
    def test_every_entry_of_the_set_is_loaded(self):
        champions = {c["api_name"] for c in _load_champions(19)}
        traits = {t["api_name"] for t in _load_traits(19)}
        items = {i["api_name"] for i in _load_items(19)}

        assert (len(champions), len(traits), len(items)) == (94, 50, 170)
        assert {"DA_Alistar19", "DA_19_Ahri"} <= champions
        assert "DA_Arcanist19" in traits
        assert {"TFT_Emblem_CHANGEME", "TFT_Consumable_ChampionDuplicator_I"} <= items

    def test_item_types(self):
        from db.seed_reference_data import item_type

        assert item_type("DA_Arcanist19_Emblem") == "emblem"
        assert item_type("TFT_Emblem_CHANGEME") == "emblem"
        assert item_type("TFT_Consumable_ChampionDuplicator_I") == "misc"
        assert item_type("DA_IonicSpark19_SmallADConsumable") == "misc"
        assert item_type("DA_IonicSpark19_GreaterEncore") == "misc"
        assert item_type("DA_KDA19_PrismaticQuestItem") == "misc"
        assert item_type("DA_Heavenscale19_HeavenlyPrayer") == "misc"
        assert item_type("DA_ScissorSalvager") == "misc"
        assert item_type("DA_AdaptiveHelm_Radiant") == "radiant"
        assert item_type("DA_CrownguardRadiant") == "radiant"
        assert item_type("DA_IonicSpark") == "completed"
        assert item_type("DA_ZZRotPortal") == "completed"

    def test_champions_use_the_square_data_dragon_icon(self):
        champion = next(c for c in _load_champions(19) if c["api_name"] == "DA_19_Ahri")

        assert champion["image"] == (
            "https://ddragon.leagueoflegends.com/cdn/16.24.1/img/tft-champion/DA_19_Ahri.png"
        )
        assert all(
            c["image"].startswith("https://ddragon.leagueoflegends.com/cdn/16.24.1/img/tft-champion/")
            and not c["image"].endswith("_Splash.png")
            for c in _load_champions(19)
        )

    def test_traits_have_no_styles_without_a_community_dragon_snapshot(self):
        assert all(trait["styles"] == [] for trait in _load_traits(19))

    def test_images_use_the_release_not_the_files_version(self, tmp_path, monkeypatch):
        import json

        from db import seed_reference_data as seed

        data = {
            "version": "19.1.0",
            "data": {
                "DA_X": {"id": "DA_X", "name": "X", "image": {"full": "DA_X.png", "group": "tft-item"}},
                "DA_Y": {"id": "DA_Y", "name": "Y", "image": {"full": "", "group": "tft-item"}},
            },
        }
        (tmp_path / "set19").mkdir()
        (tmp_path / "set19" / "tft-item.json").write_text(json.dumps(data))
        monkeypatch.setattr(seed, "REFERENCE_DIR", tmp_path)

        items = {i["api_name"]: i["image"] for i in seed._load_items(19)}

        assert items["DA_X"] == "https://ddragon.leagueoflegends.com/cdn/16.24.1/img/tft-item/DA_X.png"
        assert items["DA_Y"] is None


class TestMergeReferenceSql:
    def test_upserts_without_deleting(self, fake_bq):
        from db.seed_reference_data import merge_reference_sql

        sql = merge_reference_sql(fake_bq, "champions", "test-project.tft_staging.champions_x")

        assert sql.startswith("MERGE `test-project.tft.champions` AS t")
        assert "ON t.api_name = s.api_name" in sql
        assert "UPDATE SET name = s.name, cost = s.cost, image = s.image" in sql
        assert (
            "INSERT (api_name, name, cost, image) "
            "VALUES (s.api_name, s.name, s.cost, s.image)"
        ) in sql
        assert "DELETE" not in sql


    def test_items_are_merged_with_their_type(self, fake_bq):
        from db.seed_reference_data import merge_reference_sql

        sql = merge_reference_sql(fake_bq, "items", "test-project.tft_staging.items_x")

        assert "UPDATE SET name = s.name, item_type = s.item_type, image = s.image" in sql


class TestSeedReferenceData:
    def test_refreshes_the_stored_names_after_merging(self, fake_bq):
        from db.seed_reference_data import seed_reference_data

        seed_reference_data(fake_bq)

        sqls = [sql for sql, _ in fake_bq.queries]
        assert [s.split("`")[1] for s in sqls[:3]] == [
            "test-project.tft.champions",
            "test-project.tft.traits",
            "test-project.tft.items",
        ]
        assert "ARRAY_LENGTH(t.styles) = 0" in sqls[-2]
        assert "UPDATE `test-project.tft.participant_units`" in sqls[-1]
        assert "UPDATE `test-project.tft.unit_items`" in sqls[-1]
