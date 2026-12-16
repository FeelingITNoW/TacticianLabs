from db.trait_styles import RIOT_TRAIT_STYLES, fill_trait_styles, fill_trait_styles_sql


class TestFillTraitStylesSql:
    def test_maps_every_riot_style_code(self, fake_bq):
        sql = fill_trait_styles_sql(fake_bq)

        for code, name in RIOT_TRAIT_STYLES.items():
            assert f"WHEN {code} THEN '{name}'" in sql
        assert "ELSE 'bronze'" in sql

    def test_only_fills_traits_without_styles(self, fake_bq):
        sql = fill_trait_styles_sql(fake_bq)

        assert sql.lstrip().startswith("UPDATE `test-project.tft.traits` AS t")
        assert "ARRAY_LENGTH(t.styles) = 0" in sql

    def test_reads_recent_active_traits_from_the_partitioned_table(self, fake_bq):
        sql = fill_trait_styles_sql(fake_bq)

        assert "FROM `test-project.tft.participant_traits`" in sql
        assert "played_at >= TIMESTAMP_SUB" in sql
        assert "tier_current > 0" in sql

    def test_runs_as_one_statement(self, fake_bq):
        fill_trait_styles(fake_bq)

        assert len(fake_bq.queries) == 1
