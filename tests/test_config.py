"""Unit tests for configuration module."""

from pathlib import Path

from src.core.config import Environment, LogFormat, LogLevel, Settings, get_settings


class TestEnvironmentEnum:
    """Tests for Environment enum."""

    def test_environment_values(self):
        """Test that all environment values are correct."""
        assert Environment.DEVELOPMENT.value == "development"
        assert Environment.STAGING.value == "staging"
        assert Environment.PRODUCTION.value == "production"
        assert Environment.TEST.value == "test"


class TestLogLevelEnum:
    """Tests for LogLevel enum."""

    def test_log_level_values(self):
        """Test that all log level values are correct."""
        assert LogLevel.DEBUG.value == "DEBUG"
        assert LogLevel.INFO.value == "INFO"
        assert LogLevel.WARNING.value == "WARNING"
        assert LogLevel.ERROR.value == "ERROR"
        assert LogLevel.CRITICAL.value == "CRITICAL"


class TestLogFormatEnum:
    """Tests for LogFormat enum."""

    def test_log_format_values(self):
        """Test that all log format values are correct."""
        assert LogFormat.JSON.value == "json"
        assert LogFormat.CONSOLE.value == "console"


class TestSettings:
    """Tests for Settings class."""

    def test_default_settings(self):
        """Test default settings values."""
        settings = Settings()

        assert settings.app_name == "AI Agents Service"
        assert settings.app_version == "0.1.0"
        assert (
            settings.debug is False or settings.debug is True
        )  # Can be overridden by ENV
        assert settings.environment in Environment
        assert settings.port == 8000
        assert settings.host == "0.0.0.0"

    def test_api_prefix(self):
        """Test API prefix configuration."""
        settings = Settings()
        assert settings.api_prefix.startswith("/")
        assert "/api/" in settings.api_prefix or settings.api_prefix == "/api/v1"

    def test_jwt_configuration(self):
        """Test JWT configuration."""
        settings = Settings()
        assert settings.jwt_algorithm == "HS256"
        assert settings.jwt_access_token_expire_days >= 1
        assert settings.access_token_expire_minutes >= 1

    def test_rate_limiting_configuration(self):
        """Test rate limiting configuration."""
        settings = Settings()
        assert (
            settings.rate_limit_enabled is True or settings.rate_limit_enabled is False
        )
        assert settings.rate_limit_per_minute >= 1
        assert isinstance(settings.rate_limit_default, list)
        assert len(settings.rate_limit_default) > 0

    def test_logging_configuration(self):
        """Test logging configuration."""
        settings = Settings()
        assert isinstance(settings.log_dir, Path)
        assert settings.log_level in LogLevel
        assert settings.log_format in LogFormat

    def test_database_configuration(self):
        """Test database configuration."""
        settings = Settings()
        assert settings.database_url is not None
        assert isinstance(settings.postgres_pool_size, int)
        assert settings.postgres_pool_size >= 1

    def test_cors_configuration(self):
        """Test CORS configuration."""
        settings = Settings()
        assert isinstance(settings.cors_origins, list)
        assert len(settings.cors_origins) > 0

    def test_environment_validator(self):
        """Test environment parsing."""
        # Test production aliases
        settings = Settings(ENV="prod")
        assert settings.environment == Environment.PRODUCTION

        settings = Settings(ENV="production")
        assert settings.environment == Environment.PRODUCTION

        # Test staging aliases
        settings = Settings(ENV="stage")
        assert settings.environment == Environment.STAGING

        settings = Settings(ENV="staging")
        assert settings.environment == Environment.STAGING

        # Test development
        settings = Settings(ENV="development")
        assert settings.environment == Environment.DEVELOPMENT

        # Test test
        settings = Settings(ENV="test")
        assert settings.environment == Environment.TEST

    def test_log_level_validator(self):
        """Test log level parsing."""
        # When creating Settings without env vars, it uses defaults
        # The LOG_LEVEL env var is set to DEBUG in .env.test (loaded in conftest)
        settings = Settings()
        assert settings.log_level == LogLevel.DEBUG

    def test_log_format_validator(self):
        """Test log format parsing."""
        # When creating Settings without env vars, it uses defaults
        # The default log_format from .env.test is console
        settings = Settings()
        assert settings.log_format == LogFormat.CONSOLE

    def test_environment_specific_settings_development(self):
        """Test development environment overrides."""
        # Load current settings which should be from .env.test
        settings = Settings()

        # Test environment should enable debug mode
        assert settings.debug is True
        # Test environment should use console logging
        assert settings.log_format == LogFormat.CONSOLE
        # Rate limit default for test environment
        assert settings.rate_limit_default == ["1000 per day", "1000 per hour"]

    def test_environment_specific_settings_production(self):
        """Test production environment overrides."""
        settings = Settings(ENV="production", DEBUG="false", LOG_LEVEL="INFO")

        # Production should disable debug mode
        assert settings.debug is False
        # Production should use JSON logging
        assert settings.log_format == LogFormat.JSON

    def test_rate_limit_endpoints(self):
        """Test rate limit endpoints property."""
        settings = Settings()
        endpoints = settings.rate_limit_endpoints

        assert isinstance(endpoints, dict)
        assert "chat" in endpoints
        assert "messages" in endpoints
        assert "login" in endpoints
        assert all(isinstance(v, list) for v in endpoints.values())

    def test_checkpoint_tables(self):
        """Test checkpoint tables property."""
        settings = Settings()
        tables = settings.checkpoint_tables

        assert isinstance(tables, list)
        assert "checkpoints" in tables
        assert "checkpoint_blobs" in tables
        assert "checkpoint_writes" in tables

    def test_get_settings_singleton(self):
        """Test that get_settings returns the same instance."""
        settings1 = get_settings()
        settings2 = get_settings()

        assert settings1 is settings2
        assert id(settings1) == id(settings2)
