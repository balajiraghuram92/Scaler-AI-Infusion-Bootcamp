"""Entry point, matching the site's command: python main.py --workspace sample_project. The work is in app/cli.py."""

import sys

from app.cli import main

if __name__ == "__main__":
    sys.exit(main())
