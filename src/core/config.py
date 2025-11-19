"""Application configuration management.

This module handles environment-specific configuration loading, parsing, and management
for the application. It includes environment detection, .env file loading, and
configuration value parsing using Pydantic for type safety and validation.
"""

from enum import Enum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    """Application environment types.

    Defines the possible environments the application can run in:
    development, staging, production, and test.
    """

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TEST = "test"


class LogLevel(str, Enum):
    """Logging level options."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogFormat(str, Enum):
    """Logging format options."""

    JSON = "json"
    CONSOLE = "console"


class Settings(BaseSettings):
    """Application settings with environment variable support.

    All settings are loaded from environment variables with sensible defaults.
    Supports .env files with priority: .env.{environment}.local > .env.{environment} > .env.local > .env
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        frozen=False,  # Allow modification in model_validator
        validate_default=True,
        str_strip_whitespace=True,
    )

    # Application
    app_name: str = Field(
        default="AI Agents Service",
        alias="PROJECT_NAME",
        description="Application name",
    )
    app_version: str = Field(
        default="0.1.0",
        alias="VERSION",
        description="Application version",
    )
    debug: bool = Field(
        default=False,
        description="Enable debug mode",
    )
    environment: Environment = Field(
        default=Environment.DEVELOPMENT,
        alias="ENV",
        description="Application environment",
    )
    description: str = Field(
        default="A production-ready AI Agents service with LangGraph integration",
        alias="DESCRIPTION",
        description="Application description",
    )

    # API
    api_prefix: str = Field(
        default="/api/v1",
        alias="API_PREFIX",
        description="API prefix path",
        pattern="^/.*",
    )
    host: str = Field(
        default="0.0.0.0",
        description="API host address",
    )
    port: int = Field(
        default=8000,
        description="API port",
        ge=1,
        le=65535,
    )

    # Security & JWT
    secret_key: SecretStr = Field(
        default=SecretStr("changeme-insecure-secret-key"),
        description="Secret key for security operations (change in production!)",
    )
    access_token_expire_minutes: int = Field(
        default=30,
        description="Access token expiration time in minutes",
        ge=1,
    )
    jwt_secret_key: SecretStr | None = Field(
        default=None,
        alias="JWT_SECRET_KEY",
        description="JWT secret key for token signing",
    )
    jwt_algorithm: str = Field(
        default="HS256",
        alias="JWT_ALGORITHM",
        description="JWT signing algorithm",
    )
    jwt_access_token_expire_days: int = Field(
        default=30,
        alias="JWT_ACCESS_TOKEN_EXPIRE_DAYS",
        description="JWT access token expiration in days",
        ge=1,
    )

    # Database Configuration
    database_url: str = Field(
        default="sqlite:///./ai_agents.db",
        alias="DATABASE_URL",
        description="Database connection URL (SQLite or PostgreSQL)",
    )
    postgres_pool_size: int = Field(
        default=20,
        alias="POSTGRES_POOL_SIZE",
        description="PostgreSQL connection pool size",
        ge=1,
    )
    postgres_max_overflow: int = Field(
        default=10,
        alias="POSTGRES_MAX_OVERFLOW",
        description="PostgreSQL max overflow connections",
        ge=0,
    )

    # Redis Configuration
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        alias="REDIS_URL",
        description="Redis connection URL for caching and task queue",
    )

    # Request Signing Configuration
    require_request_signature: bool = Field(
        default=False,
        alias="REQUIRE_REQUEST_SIGNATURE",
        description="Whether to require HMAC signature on requests",
    )
    signature_secret_key: SecretStr | None = Field(
        default=None,
        alias="SIGNATURE_SECRET_KEY",
        description="Secret key for HMAC request signing",
    )

    # LLM Configuration
    openai_api_key: SecretStr | None = Field(
        default=None,
        alias="OPENAI_API_KEY",
        description="OpenAI API key",
    )
    anthropic_api_key: SecretStr | None = Field(
        default=None,
        alias="ANTHROPIC_API_KEY",
        description="Anthropic API key",
    )
    llm_api_key: SecretStr | None = Field(
        default=None,
        alias="LLM_API_KEY",
        description="Primary LLM API key",
    )
    llm_model: str = Field(
        default="gpt-4o-mini",
        alias="LLM_MODEL",
        description="LLM model name",
    )
    default_llm_temperature: float = Field(
        default=0.2,
        alias="DEFAULT_LLM_TEMPERATURE",
        description="Default LLM temperature",
        ge=0.0,
        le=2.0,
    )
    max_tokens: int = Field(
        default=2000,
        alias="MAX_TOKENS",
        description="Maximum tokens for LLM responses",
        ge=1,
    )
    max_llm_call_retries: int = Field(
        default=3,
        alias="MAX_LLM_CALL_RETRIES",
        description="Maximum LLM call retry attempts",
        ge=0,
    )

    # Langfuse Configuration
    langfuse_public_key: str | None = Field(
        default=None,
        alias="LANGFUSE_PUBLIC_KEY",
        description="Langfuse public key",
    )
    langfuse_secret_key: SecretStr | None = Field(
        default=None,
        alias="LANGFUSE_SECRET_KEY",
        description="Langfuse secret key",
    )
    langfuse_host: str | None = Field(
        default="https://cloud.langfuse.com",
        alias="LANGFUSE_HOST",
        description="Langfuse host URL",
    )

    # LangSmith Configuration
    langsmith_api_key: SecretStr | None = Field(
        default=None,
        alias="LANGSMITH_API_KEY",
        description="LangSmith API key for tracing",
    )
    langchain_tracing_v2: bool = Field(
        default=False,
        alias="LANGCHAIN_TRACING_V2",
        description="Enable LangChain tracing v2",
    )
    langchain_project: str = Field(
        default="AI Agents",
        alias="LANGCHAIN_PROJECT",
        description="LangChain project name",
    )

    # Search APIs
    tavily_api_key: SecretStr | None = Field(
        default=None,
        alias="TAVILY_API_KEY",
        description="Tavily search API key",
    )
    google_api_key: SecretStr | None = Field(
        default=None,
        alias="GOOGLE_API_KEY",
        description="Google search API key",
    )
    google_cse_id: str | None = Field(
        default=None,
        alias="GOOGLE_CSE_ID",
        description="Google Custom Search Engine ID",
    )
    serper_api_key: SecretStr | None = Field(
        default=None,
        alias="SERPER_API_KEY",
        description="Serper search API key",
    )

    # OpenAI Specific
    openai_model_name: str = Field(
        default="gpt-4o",
        alias="OPENAI_MODEL_NAME",
        description="OpenAI model name",
    )

    # External API Settings
    api_base_url: str | None = Field(
        default=None,
        alias="API_BASE_URL",
        description="Base URL for external API services",
    )

    # Deepgram Settings
    deepgram_api_key: SecretStr | None = Field(
        default=None,
        alias="DEEPGRAM_API_KEY",
        description="Deepgram API key for speech services",
    )

    # Livekit Settings
    livekit_url: str | None = Field(
        default=None,
        alias="LIVEKIT_URL",
        description="Livekit WebSocket URL",
    )
    livekit_api_key: SecretStr | None = Field(
        default=None,
        alias="LIVEKIT_API_KEY",
        description="Livekit API key",
    )
    livekit_api_secret: SecretStr | None = Field(
        default=None,
        alias="LIVEKIT_API_SECRET",
        description="Livekit API secret",
    )

    # Redis (optional)
    redis_url: str | None = Field(
        default=None,
        alias="REDIS_URL",
        description="Redis connection URL",
    )

    # CORS
    cors_origins: list[str] = Field(
        default=["http://localhost:3000"],
        alias="CORS_ORIGINS",
        description="CORS allowed origins",
    )
    allowed_origins: list[str] = Field(
        default=[],
        alias="ALLOWED_ORIGINS",
        description="Additional allowed origins (will be merged with cors_origins)",
    )

    # Rate Limiting
    rate_limit_enabled: bool = Field(
        default=True,
        description="Enable rate limiting",
    )
    rate_limit_per_minute: int = Field(
        default=60,
        description="Default rate limit per minute",
        ge=1,
    )
    rate_limit_default: list[str] = Field(
        default=["200 per day", "50 per hour"],
        alias="RATE_LIMIT_DEFAULT",
        description="Default rate limits",
    )

    # Rate limit per endpoint
    rate_limit_chat: list[str] = Field(
        default=["30 per minute"],
        alias="RATE_LIMIT_CHAT",
        description="Rate limit for chat endpoint",
    )
    rate_limit_chat_stream: list[str] = Field(
        default=["20 per minute"],
        alias="RATE_LIMIT_CHAT_STREAM",
        description="Rate limit for chat stream endpoint",
    )
    rate_limit_messages: list[str] = Field(
        default=["50 per minute"],
        alias="RATE_LIMIT_MESSAGES",
        description="Rate limit for messages endpoint",
    )
    rate_limit_register: list[str] = Field(
        default=["10 per hour"],
        alias="RATE_LIMIT_REGISTER",
        description="Rate limit for register endpoint",
    )
    rate_limit_login: list[str] = Field(
        default=["20 per minute"],
        alias="RATE_LIMIT_LOGIN",
        description="Rate limit for login endpoint",
    )
    rate_limit_root: list[str] = Field(
        default=["10 per minute"],
        alias="RATE_LIMIT_ROOT",
        description="Rate limit for root endpoint",
    )
    rate_limit_health: list[str] = Field(
        default=["20 per minute"],
        alias="RATE_LIMIT_HEALTH",
        description="Rate limit for health endpoint",
    )

    # Logging Configuration
    log_dir: Path = Field(
        default=Path("logs"),
        alias="LOG_DIR",
        description="Directory for log files",
    )
    log_level: LogLevel = Field(
        default=LogLevel.INFO,
        alias="LOG_LEVEL",
        description="Logging level",
    )
    log_format: LogFormat = Field(
        default=LogFormat.JSON,
        alias="LOG_FORMAT",
        description="Logging format (json or console)",
    )

    # Evaluation Configuration
    evaluation_llm: str = Field(
        default="gpt-4o-mini",
        alias="EVALUATION_LLM",
        description="LLM model for evaluation",
    )
    evaluation_base_url: str = Field(
        default="https://api.openai.com/v1",
        alias="EVALUATION_BASE_URL",
        description="Base URL for evaluation API",
    )
    evaluation_api_key: SecretStr | None = Field(
        default=None,
        alias="EVALUATION_API_KEY",
        description="API key for evaluation",
    )
    evaluation_sleep_time: int = Field(
        default=10,
        alias="EVALUATION_SLEEP_TIME",
        description="Sleep time between evaluations in seconds",
        ge=0,
    )

    @field_validator("environment", mode="before")
    @classmethod
    def parse_environment(cls, v) -> Environment:
        """Parse environment string to enum.

        Args:
            v: Environment value from config

        Returns:
            Environment: Parsed environment enum
        """
        if isinstance(v, Environment):
            return v

        v_lower = str(v).lower()
        if v_lower in ("production", "prod"):
            return Environment.PRODUCTION
        elif v_lower in ("staging", "stage"):
            return Environment.STAGING
        elif v_lower == "test":
            return Environment.TEST
        return Environment.DEVELOPMENT

    @field_validator("log_dir", mode="before")
    @classmethod
    def parse_log_dir(cls, v) -> Path:
        """Parse log directory to Path object.

        Args:
            v: Log directory value

        Returns:
            Path: Parsed Path object
        """
        if isinstance(v, Path):
            return v
        return Path(v)

    @field_validator("log_level", mode="before")
    @classmethod
    def parse_log_level(cls, v) -> LogLevel:
        """Parse log level string to enum.

        Args:
            v: Log level value

        Returns:
            LogLevel: Parsed log level enum
        """
        if isinstance(v, LogLevel):
            return v
        return LogLevel(v.upper())

    @field_validator("log_format", mode="before")
    @classmethod
    def parse_log_format(cls, v) -> LogFormat:
        """Parse log format string to enum.

        Args:
            v: Log format value

        Returns:
            LogFormat: Parsed log format enum
        """
        if isinstance(v, LogFormat):
            return v
        return LogFormat(v.lower())

    @model_validator(mode="after")
    def apply_environment_settings(self):
        """Apply environment-specific settings based on the current environment.

        This method overrides certain settings based on the environment
        if they haven't been explicitly set via environment variables.
        """
        # Development environment overrides
        if self.environment == Environment.DEVELOPMENT:
            # Enable debug mode in development if not explicitly disabled
            if not self.debug:
                self.debug = True
            # More verbose logging in development
            if self.log_level == LogLevel.INFO:
                self.log_level = LogLevel.DEBUG
            # Use console format for easier reading in development
            if self.log_format == LogFormat.JSON:
                self.log_format = LogFormat.CONSOLE
            # More relaxed rate limits in development
            if self.rate_limit_default == ["200 per day", "50 per hour"]:
                self.rate_limit_default = ["1000 per day", "200 per hour"]

        # Staging environment overrides
        elif self.environment == Environment.STAGING:
            self.debug = False
            if self.log_level == LogLevel.DEBUG:
                self.log_level = LogLevel.INFO
            # Moderate rate limits in staging
            if self.rate_limit_default == ["200 per day", "50 per hour"]:
                self.rate_limit_default = ["500 per day", "100 per hour"]

        # Production environment overrides
        elif self.environment == Environment.PRODUCTION:
            self.debug = False
            # Less verbose logging in production
            if self.log_level in (LogLevel.DEBUG, LogLevel.INFO):
                self.log_level = LogLevel.WARNING
            # Ensure JSON format for production logging
            self.log_format = LogFormat.JSON

        # Test environment overrides
        elif self.environment == Environment.TEST:
            self.debug = True
            self.log_level = LogLevel.DEBUG
            self.log_format = LogFormat.CONSOLE
            # Very relaxed rate limits for testing
            self.rate_limit_default = ["1000 per day", "1000 per hour"]

        # Set evaluation_api_key to llm_api_key if not set
        if not self.evaluation_api_key and self.llm_api_key:
            self.evaluation_api_key = self.llm_api_key

        # Use openai_api_key as fallback for llm_api_key
        if not self.llm_api_key and self.openai_api_key:
            self.llm_api_key = self.openai_api_key

        # Merge CORS origins if additional origins are provided
        if self.allowed_origins:
            # Combine both lists and remove duplicates
            all_origins = list(set(self.cors_origins + self.allowed_origins))
            self.cors_origins = all_origins

        return self

    @property
    def checkpoint_tables(self) -> list[str]:
        """Get checkpoint table names for LangGraph.

        Returns:
            list[str]: List of checkpoint table names
        """
        return ["checkpoint_blobs", "checkpoint_writes", "checkpoints"]

    @property
    def rate_limit_endpoints(self) -> dict[str, list[str]]:
        """Get rate limit configuration per endpoint.

        Returns:
            dict[str, list[str]]: Dictionary mapping endpoint names to rate limits
        """
        return {
            "chat": self.rate_limit_chat,
            "chat_stream": self.rate_limit_chat_stream,
            "messages": self.rate_limit_messages,
            "register": self.rate_limit_register,
            "login": self.rate_limit_login,
            "root": self.rate_limit_root,
            "health": self.rate_limit_health,
        }


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance.

    Returns:
        Settings: Singleton settings instance
    """
    return Settings()


# Create a default settings instance for convenience
settings = Settings()
