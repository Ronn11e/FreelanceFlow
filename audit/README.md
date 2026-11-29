# Security review workspace

This folder holds the security-analysis material referenced by Chapter 6 of the
report. It intentionally contains no fabricated tool output: run the commands
below on the final source and archive the raw results here.

## Scope

- In scope: `contracts/FreelanceFlow.sol` (the deployed contract).
- Out of scope: `contracts/mocks/*` (test-only helpers, never deployed) and
  `@openzeppelin/contracts/utils/ReentrancyGuard.sol` (audited upstream library).

## Tool-based analysis

```bash
# one-off install (Python 3.10+)
pipx install slither-analyzer
pipx install solc-select
solc-select install 0.8.24
solc-select use 0.8.24

# run from the project root
slither . --filter-paths "contracts/mocks|node_modules" \
  > audit/slither-report.txt 2>&1
slither --version >> audit/slither-report.txt
```

Record the tool version, the exact command and the date with the output. Each
finding must be interpreted, not merely pasted: state whether it applies, why,
what was changed, and how it was retested.

## Findings log (to be completed after the tool run)

| ID | Title | Severity | Location | Impact | Remediation | Status | Retest evidence |
|---|---|---|---|---|---|---|---|
| F-01 | | | | | | | |
| F-02 | | | | | | | |

Typical items to adjudicate for this design:

- timestamp comparisons used for the release/refund window;
- low-level call return value handling;
- reentrancy on the two payout paths;
- arbitrary `bytes32` reference written to public storage;
- absence of an emergency pause (intentional, because no admin exists);
- compiler/optimizer settings and EVM version.

## Manual review checklist

| Area | What to verify | Where |
|---|---|---|
| Checks-effects-interactions | Status set to the terminal value before `call{value:}` in both payout paths | `release`, `refundAfterDeadline` |
| Reentrancy | `nonReentrant` on both payout paths; nested call test | `ReentrancyGuard`, test T-E03 |
| Access control | `msg.sender == order.client` on both payout paths; no owner/admin | tests T-A01 – T-A04 |
| Input validation | Non-zero freelancer, distinct parties, non-zero value, future deadline | tests T-C03 – T-C07 |
| Repeated execution | Terminal states reject further transitions | tests T-S01, T-S02 |
| Secure Ether handling | Return value checked; failure reverts whole transaction | test T-E02 |
| State-transition validity | Disjoint time windows, no reversal | tests T-R02 – T-R04, T-F02, T-F03 |
| Denial of service | No loops over unbounded arrays; per-order operations only | contract review |
| Timestamp limitations | Deadline granularity is one block; cannot redirect funds | contract review |
| Integer arithmetic | Solidity 0.8.24 checked arithmetic, no `unchecked`, no casts | compiler settings |
| On-chain privacy | Only parties, amount, deadline, status, opaque hash stored | contract review |
| Emergency controls | None by design; documented as an accepted trade-off | README §9, §12 |

## Residual risks (documented, not fixed)

- No arbitration or freelancer claim path; a passive client can leave funds
  escrowed indefinitely.
- Off-chain work quality is not assessable on-chain.
- A contract client that rejects ETH can never be refunded.
- Public, permanent storage of the reference hash; low-entropy secrets must not
  be hashed on-chain.
