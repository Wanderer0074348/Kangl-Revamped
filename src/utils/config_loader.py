import tomllib
from pathlib import Path

with (Path(__file__).parent.parent.parent / "config.toml").open("rb") as _f:
    _raw = tomllib.load(_f)

scanner_max_file_read_bytes: int = _raw["scanner"]["max_file_read_bytes"]
scanner_max_scan_depth: int = _raw["scanner"]["max_scan_depth"]

detector_high_confidence_score_threshold: int = _raw["detector"]["high_confidence_score_threshold"]

ai_model: str = _raw["ai"]["model"]
chat_model: str = _raw["ai"]["chat_model"]
ai_max_tokens: int = _raw["ai"]["max_tokens"]
ai_max_config_file_bytes: int = _raw["ai"]["max_config_file_bytes"]
ai_key_config_files: list[str] = _raw["ai"]["key_config_files"]
