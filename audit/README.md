# Security review — FreelanceFlow

This folder holds the security-analysis material referenced by Chapter 6 of the
report: the verbatim tool output (`slither-report.txt`, `slither-report.json`),
the verification proof, and this write-up, which interprets each result instead
of pasting it.

| Item | Value |
|---|---|
| Contract in scope | `contracts/FreelanceFlow.sol` (227 lines, Solidity 0.8.24) |
| Deployed instance | `0x042B2FC847A82202f4cBEAC638f1d38FCda062b1` (Sepolia) |
| Tool | Slither 0.11.6, 102 detectors |
| Compiler used by the tool | solc 0.8.24, optimizer enabled (200 runs), EVM `paris` |
| Review date | 29 November 2026 |
| Outcome | 5 informational tool results, 0 high, 0 medium; 2 manual residual risks; 1 process defect found and fixed |

## 1. Scope

In scope: `contracts/FreelanceFlow.sol`, the only deployed contract.

Out of scope, with reasons:

- `contracts/mocks/*` — test harness only, never deployed (`RejectingReceiver`,
  `RejectingClient`, `ReentrantClient`, `ReentrantFreelancer`).
- `@openzeppelin/contracts/utils/ReentrancyGuard.sol` — audited upstream, pinned
  at 5.0.2 and locked by `package-lock.json`; the risk is version drift, not
  code quality, and the lockfile removes it.

## 2. Method

1. **Tool pass.** `slither . --compile-force-framework hardhat
   --hardhat-ignore-compile --filter-paths "contracts/mocks|node_modules"` on a
   freshly rebuilt artifact set. Output archived verbatim in
   `slither-report.txt`; the machine-readable form in `slither-report.json`
   keeps detector identifiers and element references.
2. **Manual pass**, one area at a time: access control, checks-effects-interactions
   and reentrancy, input validation, repeated execution, Ether handling, state
   transitions and timestamp use, denial of service, on-chain privacy, integer
   arithmetic, dependency risk, emergency controls.
3. **Adjudication.** Every result is classified as *applies / does not apply /
   accepted risk*, with the control that neutralises it and the test that
   demonstrates the behaviour. Nothing is closed on the strength of the detector
   name alone.
4. **Retest.** The full suite (`npm test`, 31 tests, 100% statement/branch/function/line
   coverage of the contract) was re-run against the final source after the
   rebuild, and Slither was re-run on the same artifacts. The tool produced the
   same five informational results and no new ones.

Reproducing the tool pass (the Python environment used is recorded in
`slither-report.txt`):

```bash
npx hardhat clean && npx hardhat compile
slither . --compile-force-framework hardhat --hardhat-ignore-compile \
  --filter-paths "contracts/mocks|node_modules" > audit/slither-report.txt 2>&1
```

## 3. Findings log

| ID | Title | Severity | Location | Impact | Remediation | Status | Retest evidence |
|---|---|---|---|---|---|---|---|
| F-01 | Block-timestamp comparisons in three deadline checks (Slither: `timestamp`) | Informational | `FreelanceFlow.sol` L141 (`createOrder`), L168 (`release`), L190 (`refundAfterDeadline`) | A validator can shift `block.timestamp` by a few seconds, so an order can cross the deadline marginally earlier or later than the wall clock | No code change: the deadline *is* the business rule, and the two windows are disjoint (`t < deadline` versus `t >= deadline`), so drift can only move the boundary, never redirect funds, bypass authorisation or enable a second payout. Documented as a timing assumption (§1.4 of the report, README §13) | Accepted and documented | Boundary pairs T-R02/T-R03 and T-F02/T-F03 show a one-second difference flipping revert into success on both sides of the same deadline; T-R04 and T-F03 confirm the closed window; full suite 31/31 after retest |
| F-02 | Low-level `call{value:}` in `release` (Slither: `low-level-calls`) | Informational | L174 | If the return value were ignored, a failed payout to a rejecting freelancer would be recorded as a successful release and the deposit would be lost | The boolean is checked and the whole transaction reverts on failure (`TransferFailed`), which also restores the `Funded` status and the balance | Accepted with control; no change needed | T-E02 (rejecting freelancer: revert, order stays `Funded`, later refund succeeds) and T-E07 (reentrant freelancer: no second release) |
| F-03 | Low-level `call{value:}` in `refundAfterDeadline` (Slither: `low-level-calls`) | Informational | L196 | Same shape as F-02, on the client side: a rejecting client contract could otherwise receive a "successful" refund that never moved ETH | Same return-value check and full revert (`TransferFailed`) | Accepted with control; no change needed | T-E03 (reentrant client cannot obtain a second refund) and T-E06 (rejecting client: revert, escrow unchanged) |
| F-04 | Forced ETH cannot be swept (manual) | Low | Whole contract (no `receive`, no `fallback`, no owner, no sweep) | `address(this).balance` can exceed the total of open orders when ETH is forced in by `selfdestruct` or a block beneficiary. The excess belongs to no order and cannot be extracted, so the contract can hold funds it can neither attribute nor return | Deliberate: a sweep would require an administrator, which reintroduces the single point of control the design removes. The surplus does not affect settlement — each order still pays out exactly the amount recorded for it — but it does mean the total balance may sit above the sum of open orders, so that equality is not claimed as an invariant | Accepted and documented (report §1.4, §6.3; README §12) | No test can repay the unknown sender. Per-order accounting is what the tests measure: T-C01, T-R01, T-F01, T-E02 and T-E06 assert both sides' balance deltas against the recorded amount, and T-E04 shows an ordinary transfer cannot add balance unintentionally |
| F-05 | Unilateral client control of settlement (manual) | Low | `release`, `refundAfterDeadline` (design) | The client decides whether to release or refund; before the deadline a passive client leaves the deposit escrowed, so the freelancer carries delivery risk | Inherent to the confirmed scope: client confirmation is the release signal and there is no arbiter. Mitigated by disclosure, a deadline the parties agree off-chain, and the refund path being available to the client after the deadline | Accepted and documented (report §1.4, §7.2; README §13) | T-S04 demonstrates the locked state (order stays `Funded`, escrow still 1 ETH after +365 days) |
| F-06 | Build artifacts were stale relative to the source (process finding, resolved) | Process | `artifacts/`, `cache/` | Slither refused to map source locations (`InvalidCompilation: source map ... falls outside the cached source`), and a stale artifact set would also break any attempt to verify a deployment made from those artifacts | `npx hardhat clean && npx hardhat compile` before analysis and again before packaging, so the analysed and verified bytecode come from the submitted source | Fixed; recompiled and re-verified | Slither completed on the refreshed artifacts with the same five results; deployment and Etherscan verification used the rebuilt artifacts; suite 31/31 afterwards |

Severity follows the usual scale (High / Medium / Low / Informational). F-01 to
F-03 are tool results; F-04 and F-05 are manual findings the tool cannot express;
F-06 is a finding about the evidence chain itself, kept in the log because
hiding it would make the rest of the evidence less trustworthy.

## 4. Which Slither results do not apply

- **`timestamp` (F-01)** — the detector is correct that the contract reads
  `block.timestamp`, and that reading is unavoidable for any deadline logic.
  What matters is the consequence: the value only decides *which* of two
  mutually exclusive exits is open, never *who* may call or *how much* moves.
  Miner/validator drift of a few seconds can therefore move a boundary, but
  cannot redirect a payment, mint a second payout or bypass `order.client`.
  The pair T-R03/T-F02 (one second apart, opposite outcomes) is the behavioural
  proof that the windows are disjoint rather than merely described as such.
- **`low-level-calls` (F-02, F-03)** — flagged because `call{value:}` bypasses
  the 2,300-gas stipend and hands control to the recipient. Both call sites
  check the returned boolean and revert on failure, and both run behind
  checks-effects-interactions plus `nonReentrant`. The tests arm hostile
  recipients on both sides (T-E02, T-E03, T-E06, T-E07) and assert *both* the
  revert and the unchanged balances, so the control is demonstrated rather than
  asserted.

## 5. Manual review summary

| Area | Result | Evidence |
|---|---|---|
| Access control | Every payout path compares `msg.sender` with `order.client`; no owner, admin, pause or upgrade role exists | T-A01 – T-A04, T-D01, contract review |
| Reentrancy / CEI | Terminal status written before the external call; `nonReentrant` as a second barrier; `Funded`-only guard | T-E03, T-E07; code reading of `release` and `refundAfterDeadline` |
| Input validation | Zero address, identical parties, zero value and non-future deadline all rejected before any state write | T-C03 – T-C07 |
| Repeated execution | Both terminal states reject any further settlement; a second call cannot spend another order's deposit | T-S01 – T-S03 |
| Ether handling | No `receive`/`fallback`; plain transfers revert; failed payout reverts the whole transaction | T-E04, T-E02, T-E06 |
| State transitions | Release window `t < deadline`, refund window `t >= deadline`, no gap, no overlap, no reversal | T-R02 – T-R04, T-F02, T-F03 |
| Denial of service | No loop over an unbounded array, no push payment, no external dependency beyond the value transfer | Contract review; order ids sequential by design |
| On-chain privacy | Only two addresses, amount, deadline, status and an opaque `bytes32` are stored; the hash must not carry personal data | Contract review; T-V01 shows the log record is reconstructable without storage reads |
| Integer arithmetic | Solidity 0.8.24 checked arithmetic; no `unchecked`, no casts, no manual overflow handling | Compiler settings in `hardhat.config.js` |
| Dependencies | OpenZeppelin 5.0.2 is the only third-party code inside the artifact, pinned in `package-lock.json` | `package.json`, `package-lock.json` |
| Emergency controls | None by design; absence of a pause is a documented trade-off, not an oversight | README §13, report §2.2 and §7.2 |

## 6. Verification proof

The verification result is recorded here as a link plus the settings panel, so a
reader does not have to trust a screenshot:

- Contract page: https://sepolia.etherscan.io/address/0x042B2FC847A82202f4cBEAC638f1d38FCda062b1#code
- Badge: **Source Code Verified — Exact Match**
- Compiler: `v0.8.24+commit.e11b9ed9`; Optimization: `Yes with 200 runs`; EVM: `paris`
- Screenshots: `screenshots/verification.png` (code page with the badge and the
  settings panel), `screenshots/deployment.png` (creation transaction, block
  12238073), `screenshots/testing.png` (`31 passing`)
- Machine-readable record: `deployment/deployment-sepolia.json`; the
  Standard-JSON-Input actually submitted is kept as
  `deployment/standard-json-input.json`, so the bytecode match can be reproduced.

## 7. Residual risks (documented, not fixed)

- No arbitration, dispute resolution or freelancer claim path.
- A passive client can leave an order `Funded` and the ETH escrowed indefinitely
  (T-S04).
- Off-chain work quality cannot be judged on-chain.
- A client that is a contract rejecting ETH can never be refunded (T-E06 shows
  the revert; the state stays `Funded`).
- Forced ETH is unrecoverable by design (F-04).
- Deadline granularity is one block timestamp (~12 s on Sepolia); parties must
  leave a margin.
- On-chain references are public forever; low-entropy secrets must not be hashed
  on-chain.
