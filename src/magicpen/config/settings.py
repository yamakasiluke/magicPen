from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class ModelSettings(BaseModel):
    provider: str = Field(default="mock", description="LangChain model provider name.")
    model: str = Field(default="mock", description="Provider model identifier.")
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)


class StorageSettings(BaseModel):
    data_dir: Path = Path(".magicpen")
    checkpoint_db: Path = Path(".magicpen/checkpoints.sqlite")
    metadata_db: Path = Path(".magicpen/runs.sqlite")
    checkpointer: Literal["sqlite", "memory"] = "sqlite"

    @model_validator(mode="after")
    def align_default_databases(self) -> "StorageSettings":
        default_data_dir = Path(".magicpen")
        if self.data_dir != default_data_dir:
            if self.checkpoint_db == default_data_dir / "checkpoints.sqlite":
                self.checkpoint_db = self.data_dir / "checkpoints.sqlite"
            if self.metadata_db == default_data_dir / "runs.sqlite":
                self.metadata_db = self.data_dir / "runs.sqlite"
        return self


class ApprovalSettings(BaseModel):
    require_edit_approval: bool = True
    require_shell_approval: bool = True
    require_test_approval: bool = False


class ApiSettings(BaseModel):
    host: str = "127.0.0.1"
    port: int = Field(default=8010, ge=1, le=65535)


class Settings(BaseSettings):
    app_name: str = "MagicPen"
    model: ModelSettings = Field(default_factory=ModelSettings)
    storage: StorageSettings = Field(default_factory=StorageSettings)
    approvals: ApprovalSettings = Field(default_factory=ApprovalSettings)
    api: ApiSettings = Field(default_factory=ApiSettings)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        env_prefix="MAGICPEN_",
        extra="ignore",
    )

    def ensure_storage_dirs(self) -> None:
        self.storage.data_dir.mkdir(parents=True, exist_ok=True)
        for database_path in (self.storage.checkpoint_db, self.storage.metadata_db):
            if str(database_path) != ":memory:":
                database_path.parent.mkdir(parents=True, exist_ok=True)

    def safe_dump(self) -> dict:
        return self.model_dump(mode="json")
