from functools import lru_cache
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore', hide_input_in_errors=True)
    database_url: str = Field(min_length=1)
    jwt_secret: str = Field(min_length=32)
    jwt_expiry_minutes: int = 60
    cors_origins: str = 'http://localhost:5173,http://localhost:8080'
    storage_backend: str = 'local'
    storage_directory: str = './data'
    s3_bucket: str = ''
    aws_region: str = 'ap-south-1'
    openai_api_key: str = ''
    openai_base_url: str | None = None
    chat_model: str = 'gpt-4o-mini'
    embedding_model: str = 'text-embedding-3-small'
    max_upload_mb: int = Field(default=10, ge=1, le=50)
    max_document_chars: int = Field(default=500000, ge=1000)
    chunk_size: int = Field(default=1400, ge=300, le=6000)
    chunk_overlap: int = Field(default=200, ge=0)
    top_k: int = Field(default=6, ge=1, le=20)
    retrieval_threshold: float = Field(default=0.35, ge=-1, le=1)
    retrieval_candidates: int = Field(default=30, ge=6, le=100)
    retrieval_mode: str = 'exact'  # exact is the recall-first tenant-safe default
    rerank_enabled: bool = True
    max_context_chars: int = Field(default=12000, ge=1000, le=40000)
    verify_claims: bool = True
    verifier_model: str | None = None
    organization_chat_limit: int = Field(default=120, ge=1, le=10000)
    organization_upload_limit: int = Field(default=40, ge=1, le=1000)
    # Pricing is user-configured by exact model; no assumed current prices.
    model_pricing_json: str = '{}'
    provider_timeout_seconds: float = Field(default=25, ge=1, le=60)
    provider_max_retries: int = Field(default=1,ge=0,le=2)

    @model_validator(mode='after')
    def validate_config(self):
        if self.jwt_secret.startswith('replace-this-'):
            raise ValueError('Generate a real JWT_SECRET before starting the service')
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError('chunk_overlap must be smaller than chunk_size')
        if self.retrieval_candidates < self.top_k or self.retrieval_mode not in {'exact','hnsw'}:
            raise ValueError('Invalid retrieval configuration')
        if self.max_context_chars < self.chunk_size+500:
            raise ValueError('Context budget must fit at least one chunk')
        if self.storage_backend not in {'local', 's3'} or (self.storage_backend == 's3' and not self.s3_bucket):
            raise ValueError('Invalid storage configuration')
        return self


@lru_cache
def settings() -> Settings:
    return Settings()
