from __future__ import annotations

import argparse
import json
from dataclasses import asdict

from nonprofit_routing import NonprofitRoutingService, account_from_environment


def main() -> None:
    parser = argparse.ArgumentParser(description="Review or apply nonprofit email routing.")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--exclude-provider")
    args = parser.parse_args()

    service = NonprofitRoutingService()
    decisions = [service.decide(job, args.exclude_provider) for job in service.sample_jobs()]
    print(json.dumps([asdict(decision) for decision in decisions], indent=2))
    if args.apply:
        account = account_from_environment()
        account.routing_set(service.capability, args.exclude_provider)
        print(json.dumps(account.routing_get(), indent=2))


if __name__ == "__main__":
    main()
