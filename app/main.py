from __future__ import annotations

import argparse
import json

from .pipeline import run_all, run_briefing, run_data_scraper, run_feature_builder


def main() -> None:
    parser = argparse.ArgumentParser(description='Morning brief pipeline')
    parser.add_argument(
        'command',
        nargs='?',
        default='all',
        choices=['scrape', 'feature', 'briefing', 'all'],
        help='Which pipeline stage to run',
    )
    parser.add_argument('--no-email', action='store_true', help='Skip email when running briefing')
    args = parser.parse_args()

    if args.command == 'scrape':
        result = run_data_scraper()
    elif args.command == 'feature':
        result = run_feature_builder()
    elif args.command == 'briefing':
        result = run_briefing(send_email=not args.no_email)
    else:
        result = run_all()

    print(json.dumps(result, indent=2, default=str))


if __name__ == '__main__':
    main()
