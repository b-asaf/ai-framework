"""The settings that apply to a repository, from three levels (DEC-066).

user     ~/.ai-framework.json                     personal preferences only
project  the nearest .ai-framework.json above the repository (a workspace folder)
repo     .ai-framework.json in the repository

The closest level that names a key wins, even with an empty value. A level may only set the keys listed for
it; others there are ignored, so a personal file cannot loosen a repository's quality checks. A file that
cannot be read raises: nothing falls back to a default silently.
"""
import json
from pathlib import Path

CONFIG_NAME = ".ai-framework.json"
USER_KEYS = ("workItem.autoState",)
PROJECT_KEYS = USER_KEYS + ("maxDiffLines", "reviewCycles", "coverage.minChangedLines", "quickLane.maxFiles",
                            "quickLane.maxLines", "xray.url", "xray.watches")


class SettingsError(Exception):
    pass


def read_file(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise SettingsError(f"{path} cannot be read: {error}") from error
    if not isinstance(data, dict):
        raise SettingsError(f"{path} must be a JSON object, got {type(data).__name__}")
    return data


def project_file(repo: Path, home: Path):
    for folder in repo.parents:
        if folder == home:
            return None
        if (folder / CONFIG_NAME).is_file():
            return folder / CONFIG_NAME
    return None


def apply(config: dict, data: dict, allowed: tuple, path: Path, sources: dict) -> None:
    for key in allowed:
        parent, _, child = key.rpartition(".")
        found = data.get(parent, {}) if parent else data
        if isinstance(found, dict) and child in found:
            target = config.setdefault(parent, {}) if parent else config
            target[child] = found[child]
            sources[key] = str(path)


def load(repo, home=None) -> tuple:
    """(settings, {shared key: the file it came from}) for a repository."""
    repo = Path(repo).resolve()
    home = Path(home or Path.home()).resolve()
    config, sources = {}, {}
    project = project_file(repo, home)
    for path, allowed in ((home / CONFIG_NAME, USER_KEYS), (project, PROJECT_KEYS)):
        if path:
            apply(config, read_file(path), allowed, path, sources)
    own = read_file(repo / CONFIG_NAME)
    for key, value in own.items():
        inherited = config.get(key)
        config[key] = {**inherited, **value} if isinstance(inherited, dict) and isinstance(value, dict) else value
    apply({}, own, PROJECT_KEYS, repo / CONFIG_NAME, sources)
    return config, sources
