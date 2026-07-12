from __future__ import annotations


from symph.config.feature_flags import FeatureFlagService
from symph.config.profiles import PROFILES, apply_profile_overrides
from symph.config.settings import SymphConfig


class TestSymphConfig:
    def test_default_config_has_expected_structure(self) -> None:
        cfg = SymphConfig()
        assert cfg.server.host == "127.0.0.1"
        assert cfg.server.port == 8000
        assert cfg.database.url.startswith("sqlite+aiosqlite")
        assert cfg.auth.enabled is False
        assert cfg.logging.level == "info"
        assert cfg.profile.name == "personal"

    def test_can_override_via_constructor(self) -> None:
        cfg = SymphConfig(server={"host": "0.0.0.0", "port": 9090})
        assert cfg.server.host == "0.0.0.0"
        assert cfg.server.port == 9090


class TestProfileSystem:
    def test_all_profiles_defined(self) -> None:
        expected = {"personal", "development", "testing", "production", "enterprise"}
        assert set(PROFILES.keys()) == expected

    def test_personal_profile(self) -> None:
        overrides = PROFILES["personal"]
        assert overrides["server"]["host"] == "127.0.0.1"
        assert overrides["auth"]["enabled"] is False

    def test_production_profile(self) -> None:
        overrides = PROFILES["production"]
        assert overrides["server"]["host"] == "0.0.0.0"
        assert overrides["server"]["workers"] == 4
        assert overrides["auth"]["enabled"] is True
        assert overrides["monitoring"]["enabled"] is True

    def test_apply_profile_personal(self) -> None:
        cfg = SymphConfig()
        result = apply_profile_overrides(cfg, "personal")
        assert result.server.host == "127.0.0.1"
        assert result.auth.enabled is False

    def test_apply_profile_production(self) -> None:
        cfg = SymphConfig()
        result = apply_profile_overrides(cfg, "production")
        assert result.server.host == "0.0.0.0"
        assert result.server.workers == 4
        assert result.auth.enabled is True

    def test_unknown_profile_returns_unchanged(self) -> None:
        cfg = SymphConfig(profile={"name": "unknown"})
        result = apply_profile_overrides(cfg, "nonexistent")
        assert result.server.host == "127.0.0.1"

    def test_profile_does_not_affect_unrelated_fields(self) -> None:
        cfg = SymphConfig(server={"host": "10.0.0.1"})
        result = apply_profile_overrides(cfg, "personal")
        assert result.server.host == "127.0.0.1"


class TestFeatureFlags:
    def test_defaults_are_disabled(self) -> None:
        svc = FeatureFlagService()
        assert svc.is_enabled("library_auto_scan") is False

    def test_can_enable_flag(self) -> None:
        svc = FeatureFlagService()
        svc.enable("test_flag")
        assert svc.is_enabled("test_flag") is True

    def test_can_disable_flag(self) -> None:
        svc = FeatureFlagService({"test_flag": True})
        svc.disable("test_flag")
        assert svc.is_enabled("test_flag") is False

    def test_all_returns_copy(self) -> None:
        svc = FeatureFlagService({"a": True, "b": False})
        all_flags = svc.all()
        assert all_flags == {"a": True, "b": False}

    def test_reset_clears_all(self) -> None:
        svc = FeatureFlagService({"a": True})
        svc.reset()
        assert svc.is_enabled("a") is False

    def test_unknown_flag_returns_false(self) -> None:
        svc = FeatureFlagService()
        assert svc.is_enabled("nonexistent") is False


class TestDatabaseBase:
    def test_utcnow_returns_datetime(self) -> None:
        from symph.database.base import utcnow
        from datetime import datetime
        result = utcnow()
        assert isinstance(result, datetime)
        assert result.tzinfo is not None
