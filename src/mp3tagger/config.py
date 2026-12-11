"""Read config file"""

import os
import shutil
import sys
from configparser import BasicInterpolation, ConfigParser
from pathlib import Path

from platformdirs import user_config_dir

PROJECT_ROOT = Path(__file__).parent.parent.parent

# Config file provided as part of the package
DEFAULT_CONFIG_FILE = os.path.join(
    os.path.dirname(os.path.realpath(__file__)), "data", "mp3tagger.ini"
)


def _config_dir() -> str:
    app_name = "net.dmlane"
    # Keep existing appdirs configs when platformdirs interprets XDG_CONFIG_HOME differently.
    if sys.platform == "darwin":
        legacy_base = os.path.expanduser("~/Library/Application Support")
    elif sys.platform.startswith("linux"):
        legacy_base = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    else:
        return user_config_dir(app_name)
    legacy_dir = os.path.join(legacy_base, app_name)
    if os.path.isfile(os.path.join(legacy_dir, "mp3tagger.ini")):
        return legacy_dir
    return user_config_dir(app_name)


CONFIG_DIR = _config_dir()
CONFIG = os.path.join(CONFIG_DIR, "mp3tagger.ini")

# These will be used by ConfigParser to expand variables in the ini file
VARS: dict[str, str] = {
    # "BLANK": "blank",
}


class EnvInterpolation(BasicInterpolation):  # pylint: disable=too-few-public-methods
    """Interpolation which expands environment variables in values."""

    def before_get(self, parser, section, option, value, defaults):  # pylint: disable=too-many-arguments
        """Expand environment variables in values"""
        value = super().before_get(parser, section, option, value, defaults)

        return os.path.expanduser(value)


def read_config(section, ini_path=None):
    """Read config file - returning a dictionary of config values from section"""
    if ini_path is None:
        # config not in correct location so create it from the default ini file
        configs_to_read = [DEFAULT_CONFIG_FILE, CONFIG]
        if not os.path.exists(CONFIG):
            if not os.path.exists(DEFAULT_CONFIG_FILE):
                raise FileNotFoundError(DEFAULT_CONFIG_FILE)
            os.makedirs(CONFIG_DIR, exist_ok=True)
            shutil.copy(DEFAULT_CONFIG_FILE, CONFIG)
    else:
        if not os.path.exists(ini_path):
            raise FileNotFoundError(ini_path)
        configs_to_read = [ini_path]
    config = ConfigParser(
        interpolation=EnvInterpolation(),
        defaults=VARS,
    )
    # We need to read the default config file first in case sections or fields have been
    # added to the default config file.
    # The 2nd file overrides the 1st one
    config.read(configs_to_read)
    return dict(config[section])
