"""Tests for the settings composition root."""

from config import settings


class TestSettings:
    """Cases for the merged settings object."""

    def test_environment_name_is_interpolated_into_scoped_values(self) -> None:
        """Environment-scoped names must never reach an adapter unresolved."""
        assert settings.app_env_name == "test"
        assert settings.metrics_config.namespace == "test.embedding_api"
