import os
from collections.abc import Mapping

import yaml

DEFAULT_CONFIG_FILE = "config.yaml"
CUSTOM_CONFIG_FILE = os.path.join("data", ".config.yaml")


class ConfigValidationError(Exception):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("\n".join(errors))


def get_project_dir():
    """Return xiaozhi-server project root path."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"


def _format_yaml_error(file_label: str, error: yaml.YAMLError) -> str:
    mark = getattr(error, "problem_mark", None)
    problem = getattr(error, "problem", None) or str(error)
    if mark is not None:
        return (
            f"`{file_label}` has invalid YAML at line {mark.line + 1}, column {mark.column + 1}: "
            f"{problem}. Please fix indentation/colon syntax and try again."
        )
    return f"`{file_label}` has invalid YAML: {problem}"


def _read_yaml_mapping(path: str, file_label: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as file:
            content = yaml.safe_load(file)
    except yaml.YAMLError as error:
        raise ConfigValidationError([_format_yaml_error(file_label, error)]) from error
    except OSError as error:
        raise ConfigValidationError([f"Cannot read `{file_label}`: {error}"]) from error

    if content is None:
        return {}
    if not isinstance(content, Mapping):
        raise ConfigValidationError(
            [
                f"`{file_label}` must be a YAML mapping object. "
                "Example: `server: { websocket: ws://127.0.0.1:8000/xiaozhi/v1/ }`."
            ]
        )
    return dict(content)


def _merge_configs(base: dict, override: dict) -> dict:
    merged = dict(base)
    for key, value in override.items():
        base_value = merged.get(key)
        if isinstance(base_value, Mapping) and isinstance(value, Mapping):
            merged[key] = _merge_configs(dict(base_value), dict(value))
        else:
            merged[key] = value
    return merged


def _is_non_empty_text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _validate_mvp_required_keys(config: dict) -> list[str]:
    errors = []

    server_config = config.get("server")
    if not isinstance(server_config, Mapping) or not _is_non_empty_text(
        server_config.get("websocket")
    ):
        errors.append(
            "Missing required `server.websocket`. Add it to `data/.config.yaml`, for example: "
            "`server.websocket: ws://127.0.0.1:8000/xiaozhi/v1/`."
        )

    selected_module = config.get("selected_module")
    selected_llm = ""
    if not isinstance(selected_module, Mapping) or not _is_non_empty_text(
        selected_module.get("LLM")
    ):
        errors.append(
            "Missing required `selected_module.LLM`. Set it to an existing provider under `LLM`."
        )
    else:
        selected_llm = selected_module["LLM"].strip()

    llm_config = config.get("LLM")
    if selected_llm:
        if not isinstance(llm_config, Mapping):
            errors.append(
                "Missing required `LLM` section. Define providers before selecting one in `selected_module.LLM`."
            )
        else:
            selected_llm_config = llm_config.get(selected_llm)
            if not isinstance(selected_llm_config, Mapping):
                errors.append(
                    f"`selected_module.LLM` is `{selected_llm}`, but `LLM.{selected_llm}` was not found."
                )
            elif not _is_non_empty_text(selected_llm_config.get("api_key")):
                errors.append(
                    f"`LLM.{selected_llm}.api_key` is required and cannot be empty. "
                    f"Please set it in `data/.config.yaml`."
                )

    return errors


def validate_startup_config(require_custom_config: bool = True) -> None:
    project_dir = get_project_dir()
    default_config_path = os.path.join(project_dir, DEFAULT_CONFIG_FILE)
    custom_config_path = os.path.join(project_dir, CUSTOM_CONFIG_FILE)

    if require_custom_config and not os.path.exists(custom_config_path):
        raise ConfigValidationError(
            [
                "Missing `data/.config.yaml`. Create `data/.config.yaml` first, then re-run the check."
            ]
        )

    default_config = _read_yaml_mapping(default_config_path, "config.yaml")
    custom_config = {}
    if os.path.exists(custom_config_path):
        custom_config = _read_yaml_mapping(custom_config_path, "data/.config.yaml")

    merged_config = _merge_configs(default_config, custom_config)
    validation_errors = _validate_mvp_required_keys(merged_config)
    if validation_errors:
        raise ConfigValidationError(validation_errors)


def format_validation_error(error: ConfigValidationError) -> str:
    lines = ["[CONFIG CHECK] Failed. Please fix the following:"]
    for index, message in enumerate(error.errors, start=1):
        lines.append(f"{index}. {message}")
    lines.append("After fixing the config, run: python app.py --check-config")
    return "\n".join(lines)
