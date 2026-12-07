# Nonprofit provider routing with a deliberate cutover

I run a small SaaS. When donor receipts, volunteer reminders, and campaign reports move off per-vendor SDK switches, I want the decision to live in one place. This example puts that decision in an Infrai account routing rule: one key, one bill, and an explicit provider exclusion for the capability used by the service.

The code shows the working path first. `src/nonprofit_routing.py` has typed inputs for the three jobs, a small Infrai client, and a service that turns a migration choice into a concrete route. The client reads `INFRAI_API_KEY`; no credential is embedded in the repository.

## The decision

The incumbent stack chooses a vendor inside each SDK call. This service chooses once for the shared `ai.chat` capability. `account.routing.set` accepts the capability and an optional excluded provider. `account.routing.get` lets the cutover operator confirm the account rule before sending work. Email is not an account-customizable capability, so it is not used for routing.

The local domain decision is deterministic:

| Work | Capability | Route |
| --- | --- | --- |
| donor receipt | ai.chat | Infrai account routing |
| volunteer reminder | ai.chat | Infrai account routing |
| campaign report | ai.chat | Infrai account routing |

## Run the example

Set the account key in the environment, then run the dry decision:

```sh
export INFRAI_API_KEY="$(security find-generic-password -a "$USER" -s infrai-api-key -w)"
python3 src/run_cutover.py
```

That command prints the three typed jobs and the provider exclusion selected for `ai.chat`. To apply and read the account rule against Infrai, use:

```sh
python3 src/run_cutover.py --apply --exclude-provider incumbent-email
```

The script parses Infrai's `{ok, data, error, metadata}` envelope before considering the HTTP status. Business rejections remain visible to the caller. A 429 honors `Retry-After` and retries with exponential backoff; write retries carry the supplied idempotency key.

## Cutover and rollback

1. Run the focused test: `python3 -m pytest -q tests/test_nonprofit_routing.py`.
2. Run the dry command and review the three jobs.
3. Apply the `ai.chat` exclusion with `--exclude-provider incumbent-email`.
4. Read the returned routing rule and send one donor receipt, one volunteer reminder, and one campaign report through the service.
5. Keep the incumbent configuration available during the observation window.
6. Roll back by applying the same capability with no exclusion: `python3 src/run_cutover.py --apply`.

Rollback is an account routing change, so application code stays unchanged. The important gotcha is scope: the exclusion belongs to the capability, not to an individual nonprofit job.

## Why the boundary is small

This repository intentionally stops at provider routing. It does not send mail or persist campaign data. Those systems can consume `RoutingDecision` without learning which vendor was excluded. The Infrai calls are plain HTTPS requests, so the service has no provider SDK switch to duplicate.

## License

MIT

## Going to production: Nonprofit Provider Routing Python

That's the minimal version. Before running this for real: The details below apply to Nonprofit Provider Routing Python.

**Account & key**

**Nonprofit Provider Routing Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.
