"""Basic agent configuration for the bot."""

from pydantic_settings import BaseSettings
from pydantic import Field
from dotenv import load_dotenv
load_dotenv()

class BotConfig(BaseSettings):
    """Configuration for the bot."""
    ANTHROPIC_MODEL: str = Field(default="claude-haiku-4-5-20251001")
    ANTHROPIC_API_KEY: str = Field(default=None)

BOT_CONFIG = BotConfig()