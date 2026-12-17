import logging
import sys

from layz.app import run
from layz.config import ConfigError, load_settings


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        settings = load_settings()
    except ConfigError as error:
        sys.exit(str(error))
    run(settings)


if __name__ == "__main__":
    main()
