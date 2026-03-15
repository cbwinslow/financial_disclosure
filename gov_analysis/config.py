from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    database_url: str = "postgresql://postgres:postgres@localhost:5432/gov_analysis"
    vector_db_path: str = "./data/vector_db"

    fec_api_key: Optional[str] = "FpB5TzG4hjf7W9IwjBsdTKGyQImqhhidMKRLDXFm"

    openfec_api_base: str = "https://api.open.fec.gov/v1"
    capitol_trades_base: str = "https://www.capitoltrades.com"

    spacy_model: str = "en_core_web_sm"

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
