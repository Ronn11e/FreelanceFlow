# FreelanceFlow — A Smart Contract Escrow for Digital Freelance Services

**CSIT5760 Blockchain and Smart Contracts — Individual Project**
**Lin Yirong, 21191905**
**Repository:** https://github.com/Ronn11e/FreelanceFlow

FreelanceFlow escrows one native-ETH order per record between a client and a named freelancer. The client funds the order on creation. Before the deadline only the client can release the payment to the freelancer; at or after the deadline only the client can refund the deposit. Nothing executes automatically, and there is no owner, administrator, or pause role: authorisation is evaluated per order, and every state change is recorded by a public event so any third party can reconstruct an order from chain data.

- Contract: `contracts/FreelanceFlow.sol`
- Solidity: `0.8.24`, optimizer enabled, `runs = 200`, EVM version `paris`
- Network: Ethereum Sepolia (chain ID `11155111`), test ETH only
- Tests: Hardhat + Mocha/Chai + `hardhat-network-helpers`

## 1. Repository layout

```
FreelanceFlow/
├── contracts/
│   ├── FreelanceFlow.sol          # the escrow contract
│   └── mocks/                     # test-only, never deployed
│       ├── RejectingReceiver.sol  # refuses ETH
│       ├── RejectingClient.sol    # refuses a refund
│       ├── ReentrantClient.sol    # attempts re-entrancy on refund
│       └── ReentrantFreelancer.sol# attempts re-entrancy on release
├── test/
│   ├── FreelanceFlow.test.js      # 31 positive/negative/boundary/state tests
│   ├── test-output.txt            # captured npm test + coverage output
│   └── gas-report.txt             # captured REPORT_GAS run
├── scripts/
│   ├── deploy.js                  # deploys and writes deployment records
│   ├── interact.js                # show / create / release / refund helper
│   ├── make-figures.ps1           # regenerates the two report figures
│   ├── fill-report-placeholders.ps1  # fills the report from the deployment record
│   └── package.ps1                # assembles and zips the submission package
├── deployment/
│   ├── deployment-information.txt # human-readable deployment record
│   ├── deployment-sepolia.json    # machine-readable deployment record
│   ├── standard-json-input.json   # exact compiler input used for verification
│   └── README.md
├── audit/
│   ├── README.md                  # scope, methodology, findings log, retest evidence
│   ├── slither-report.txt         # verbatim tool output
│   ├── slither-report.json        # machine-readable tool output
│   └── verification-proof.txt     # Etherscan v2 API record of the exact-match verification
├── report/
│   ├── CSIT5760_Final_Project_Report_LinYirong_21191905.docx / .pdf
│   └── figures/                   # figure1-architecture.png, figure2-state-machine.png
├── screenshots/
│   ├── deployment.png             # deployment transaction page
│   ├── verification.png           # verified contract page, exact match
│   └── testing.png                # npm test run and coverage summary
├── hardhat.config.js
├── package.json
├── package-lock.json
├── .env.example
├── .gitignore
└── README.md
```

The order struct field is named `referenceHash` because `reference` is a reserved keyword in Solidity 0.8.24; it carries the same meaning as "reference" in the proposal.

Two folder names differ from the guideline's recommended structure because they follow the development environment: tests live in `test/` (Hardhat's fixed convention) rather than `tests/`, and the deployment and interaction scripts live in `scripts/` rather than `deployment/deployment-script`. The scripts write their output into `deployment/`, so the package still contains the required deployment record and the script that produced it.

## 2. Software prerequisites

| Tool | Version used |
|---|---|
| Node.js | 22.23.2 (any LTS ≥ 18 works) |
| npm | 10.9.8 |
| Hardhat | 2.30.0 |
| Solidity compiler | 0.8.24 (`solc 0.8.24`) |
| OpenZeppelin Contracts | 5.0.2 |
| @nomicfoundation/hardhat-toolbox | 5.0.0 |
| ethers.js | 6.17.0 (via the toolbox) |
| MetaMask | any current browser build, Sepolia enabled |

## 3. Installation

```bash
npm install
Copy-Item .env.example .env   # PowerShell; then edit .env with your RPC URL, test key, Etherscan key
```

`.env` is ignored by Git. Use a dedicated test-only wallet that holds Sepolia test ETH; never a key with real funds.

## 4. Compilation

```bash
npm run compile
```

The compiler version, optimizer settings and EVM version in `hardhat.config.js` are the exact settings used for deployment and Etherscan verification.

## 5. Tests

```bash
npm test                 # full suite
npm run coverage         # solidity-coverage report
$env:REPORT_GAS="true"; npm test   # PowerShell: print a gas-usage table
```

Expected result: all tests pass. The suite covers the categories required by the guideline:

| ID | Requirement validated | Scenario | Expected result |
|---|---|---|---|
| T-D01 | Deployment | Fresh deployment | `orderCount = 0`, no `owner`/`pause`/upgrade functions |
| T-C01 | Positive | Create order | Funded state, ETH escrowed, `OrderCreated` emitted with all fields |
| T-C02 | Positive | Two orders | Sequential ids 1 and 2, independent records |
| T-C03 | Negative input | `msg.value = 0` | Revert `ZeroValue` |
| T-C04 | Negative input | Zero freelancer | Revert `ZeroAddress` |
| T-C05 | Negative input | Freelancer = client | Revert `IdenticalParties` |
| T-C06 | Negative input | Past deadline | Revert `DeadlineNotInFuture` |
| T-C07 | Boundary | Deadline = current timestamp | Revert `DeadlineNotInFuture` |
| T-A01 | Access | Freelancer calls `release` | Revert `NotClient`, state unchanged |
| T-A02 | Access | Outsider calls `release` | Revert `NotClient`, balances unchanged |
| T-A03 | Access | Freelancer calls `refundAfterDeadline` | Revert `NotClient` |
| T-A04 | Access | Outsider calls `refundAfterDeadline` | Revert `NotClient` |
| T-R01 | Positive | Client releases before deadline | Released, freelancer paid once, `OrderReleased` |
| T-R02 | Boundary | Release at `deadline - 1` | Succeeds |
| T-R03 | Boundary | Release at exactly `deadline` | Revert `ReleaseWindowClosed`, still Funded |
| T-R04 | Boundary | Release after deadline | Revert `ReleaseWindowClosed` |
| T-F01 | Positive | Refund after deadline | Refunded, client repaid, `OrderRefunded` |
| T-F02 | Boundary | Refund at exactly `deadline` | Succeeds |
| T-F03 | Boundary | Refund at `deadline - 1` | Revert `RefundWindowNotOpen` |
| T-S01 | State / repetition | Release twice, then refund | All revert `OrderNotFunded`, no second payout |
| T-S02 | State / repetition | Refund twice, then release | All revert `OrderNotFunded` |
| T-S03 | State | Settle one of two open orders | Other order untouched, escrow still holds its ETH |
| T-S04 | Accepted limitation | Client never acts after deadline | Order stays Funded, ETH stays escrowed |
| T-E01 | Unknown id | ids 0, 42, 99 | Revert `UnknownOrder` |
| T-E02 | Ether handling | Freelancer rejects ETH | Revert `TransferFailed`, order still Funded, refund still possible |
| T-E03 | Reentrancy | Client contract re-enters on refund | Revert `TransferFailed`, no second transfer |
| T-E04 | Ether handling | Plain ETH transfer to contract | Reverts (no `receive`/`fallback`) |
| T-E05 | Boundary | 1 wei payment | Accepted and escrowed |
| T-E06 | Ether handling | Client contract rejects refund | Revert `TransferFailed`, order still Funded |
| T-E07 | Reentrancy | Freelancer re-enters `release` on payout | Revert `TransferFailed`, no second transfer |
| T-V01 | Events / audit | Reconstruct order from logs | `OrderCreated` and `OrderReleased` filters return correct fields |

Measured coverage (`npm run coverage`): `FreelanceFlow.sol` reaches **100% statements, 100% branches, 100% functions, 100% lines**. The repository-wide figure is lower only because the test-only mocks contain deliberately unused paths.

## 6. Deployment to Sepolia

1. Fund a test wallet with Sepolia ETH (a faucet such as `https://sepoliafaucet.com`).
2. Put `SEPOLIA_RPC_URL`, `PRIVATE_KEY`, `ETHERSCAN_API_KEY` in `.env`.
3. Deploy:

```bash
npm run deploy:sepolia
```

The script writes two records and prints the full deployment metadata:

- `deployment/deployment-sepolia.json` — machine-readable
- `deployment/deployment-information.txt` — required human-readable record

It captures network, chain ID, contract address, deployer, transaction hash, block number and timestamp, compiler and optimizer settings, EVM version, deployment tool, deployment time and the Etherscan URL.

Deployment record (Sepolia, 29 November 2026 — copied from `deployment/deployment-sepolia.json`):

| Field | Value |
|---|---|
| Network / chain ID | Sepolia / `11155111` |
| Contract | `FreelanceFlow` |
| Contract address | `0x042B2FC847A82202f4cBEAC638f1d38FCda062b1` |
| Deployer address | `0xb56F832d46f01ad7E7B1f7DF5EbDE3A698B8cf9A` |
| Deployment tx hash | `0x3a02bb61e3d1890e6f6ade7960a5a59b0f4cb25fad10d4dfc48232cbef0f8a24` |
| Block number | `12238073` |
| Block timestamp | 2026-11-29 17:03 UTC |
| Compiler / optimizer | `0.8.24` (`0.8.24+commit.e11b9ed9`) / enabled, 200 runs |
| EVM version | `paris` |
| Etherscan URL | https://sepolia.etherscan.io/address/0x042B2FC847A82202f4cBEAC638f1d38FCda062b1#code |

## 7. Verification on Etherscan

```bash
npx hardhat verify --network sepolia 0x042B2FC847A82202f4cBEAC638f1d38FCda062b1
```

No constructor arguments are used. Verification must use the same compiler
(`0.8.24`), optimizer (`enabled`, `200` runs) and EVM version (`paris`) as the
deployment; these are fixed in `hardhat.config.js`, so no flags are needed.

The deployed source is verified: the contract page shows **Exact Match** with
`v0.8.24+commit.e11b9ed9`, `Yes with 200 runs` and `paris` — the settings recorded
in the table above. Note that `etherscan.apiKey` in `hardhat.config.js` is a bare
string, which selects the Etherscan API v2 endpoint; the per-network object form
is the retired v1 API and is rejected with a "deprecated V1 endpoint" error.

## 8. Interacting with the contract

`scripts/interact.js` is driven by environment variables:

```bash
# Read an order
$env:CONTRACT_ADDRESS="0x..."; $env:ORDER_ID="1"; $env:ACTION="show"; npx hardhat run scripts/interact.js --network sepolia

# Create a funded order (0.01 ETH, deadline in 60 minutes)
$env:CONTRACT_ADDRESS="0x..."; $env:ACTION="create"; $env:FREELANCER_ADDRESS="0x..."; $env:AMOUNT_ETH="0.01"; $env:DEADLINE_MINUTES="60"; npx hardhat run scripts/interact.js --network sepolia

# Release before the deadline (client signer only)
$env:CONTRACT_ADDRESS="0x..."; $env:ACTION="release"; $env:ORDER_ID="1"; npx hardhat run scripts/interact.js --network sepolia

# Refund at or after the deadline (client signer only)
$env:CONTRACT_ADDRESS="0x..."; $env:ACTION="refund"; $env:ORDER_ID="1"; npx hardhat run scripts/interact.js --network sepolia
```

The signing account must be the client for `release` and `refund`. The same calls can be made from Remix or the Etherscan "Write Contract" tab.

## 9. Roles and account assumptions

| Role | Rights | Notes |
|---|---|---|
| Client | Creates and funds an order; the only account allowed to `release` or `refundAfterDeadline` | Becomes `order.client`; identified by `msg.sender` |
| Freelancer | Receives the deposit on release; has no on-chain rights | Cannot release, refund, or reclaim |
| Any third party | Read-only: `getOrder`, events | Can audit every order from chain data |
| Owner / admin | None | The contract has no owner, admin, pause, or upgrade role |

Each order is independent; being the client of one order grants no rights over another.

## 10. State machine

```
                 createOrder (payable)
                        │
                        ▼
                    ┌───────┐   release (client, t < deadline)   ┌──────────┐
                    │Funded │ ─────────────────────────────────▶ │Released  │ terminal
                    └───────┘                                    └──────────┘
                        │
                        │  refundAfterDeadline (client, t >= deadline)
                        ▼
                    ┌─────────┐
                    │Refunded │ terminal
                    └─────────┘
```

The two windows are disjoint (`< deadline` versus `>= deadline`), and terminal states reject any further transition, so an order can pay out at most once.

## 11. External libraries and reused code

| Library | Exact version | What is used | Why |
|---|---|---|---|
| `@openzeppelin/contracts` | `5.0.2` | `utils/ReentrancyGuard.sol` (`nonReentrant` modifier) | Audited reentrancy guard; complements the CEI ordering already used in the payout functions |
| `hardhat` | `2.30.0` | Build, test runner, network, verification | Reproducible compilation and automated tests |
| `@nomicfoundation/hardhat-toolbox` | `5.0.0` | ethers v6, chai matchers, network helpers, coverage, gas reporter, verify | Standard Hardhat toolchain |

`ReentrancyGuard` is the only third-party code inside the deployed contract. The escrow logic, access control, state machine, events, and errors are original to this project. Test-only mocks under `contracts/mocks/` are never deployed.

## 12. Security considerations

| Risk | Control | Evidence |
|---|---|---|
| Unauthorised release or refund | Every payout path requires `msg.sender == order.client`; no owner or admin exists | T-A01 – T-A04 |
| Reentrancy / duplicate payout | Checks-effects-interactions: status set to the terminal state before the external call; `nonReentrant` guard; `Funded`-only checks | T-S01, T-S02, T-E03, T-E07 |
| Deadline race | Disjoint windows: release requires `block.timestamp < deadline`, refund requires `>= deadline` | T-R02 – T-R04, T-F02, T-F03 |
| Transfer failure / lost deposit | Low-level `call{value:}` return value checked on both payout paths; failure reverts the whole transaction, restoring state and balance | T-E02, T-E06 |
| Funds locked by client inaction | Accepted limitation, documented; the client can always refund after the deadline, but must submit the transaction | T-S04 |
| Data exposure | Only parties, amount, deadline, status and an opaque `bytes32` reference are stored; the reference must be a hash of non-sensitive material | Contract review |
| Stray ETH / forced balance | No `receive`/`fallback`; plain transfers revert, so apart from forced ETH the contract holds ETH only against open orders. Forced ETH (F-04) can leave the total balance above the sum of open orders; it is unattributable and cannot be extracted, but does not change what any order settles | T-E04 |
| Timestamp manipulation | `block.timestamp` is used only for the deadline window; a validator can shift it by seconds, which is within the agreed commercial tolerance and cannot redirect funds | Manual review |
| Integer arithmetic | Solidity 0.8.24 checked arithmetic; no unchecked blocks, no casts | Compiler settings |

Residual risks are documented rather than hidden: the contract cannot judge off-chain work quality, does not arbitrate disputes, and cannot force a party to act.

## 13. Known limitations

- No arbitration, dispute resolution, or freelancer claim path; a bilateral exit is future work.
- The client has unilateral settlement control: it can refuse to release and refund after the deadline, so the freelancer carries delivery risk. Client confirmation is the release signal, as stated in the proposal scope.
- No partial payments, cancellation, fees, or ERC-20/ERC-721 support.
- Refunds are never automatic: a passive client leaves the order `Funded` and the ETH escrowed indefinitely.
- A client that is a contract rejecting ETH cannot be refunded (it would revert); EOAs are unaffected.
- Forced ETH (`selfdestruct` or a block beneficiary) cannot be attributed to any order and cannot be swept; the total balance may therefore exceed the sum of open orders, although each order still settles exactly its recorded amount (F-04).
- Deadline precision is one block timestamp (~12 s on Sepolia); parties should leave a margin.
- Order ids are sequential; the contract is intended for low-to-moderate volume, not a high-throughput marketplace.
- On-chain references are public forever; never store personal or confidential data, even hashed low-entropy values.
- Sepolia is a test network: the ETH has no value and the contract has not been audited for mainnet economics.

## 14. Reproducing the submission package

```
21191905_LinYirong_CSIT5760_FinalProject/
├── report.pdf                          # final report, 29 pages
├── Project_Proposal_LinYirong_21191905.pdf / .docx
│                                       # the November proposal, included as the course requires
├── README.md
├── contracts/                          # FreelanceFlow.sol and the test-only mocks
├── test/                               # test suite and captured test/gas output
├── scripts/                            # deploy, interact, figures, packaging
├── deployment/                         # deployment records and compiler input
├── audit/                              # Slither output, verification proof, audit write-up
├── report/                             # report source: docx, pdf, figures
├── screenshots/                        # deployment, verification, testing
├── hardhat.config.js
├── package.json / package-lock.json
└── .env.example / .gitignore
```

Do not include `node_modules/`, `.env`, private keys, seed phrases, or API keys. The final PDF report is produced from `report/` — copy the exported PDF into the package root as `report.pdf`; the audit write-up referenced by the report lives in `audit/`, and the raw test and gas output in `test/`. After deploying, run `.\scripts\fill-report-placeholders.ps1 -RepoUrl "<repository>"` to replace the bracketed fields in the report and re-export the PDF in one step.

## 15. Report and audit artefacts

| Artefact | Produced by | Notes |
|---|---|---|
| `report/CSIT5760_Final_Project_Report_LinYirong_21191905.pdf` | Word (official template; text, table of contents and PDF export) | Filled from the official template; 29 pages |
| `report/figures/figure1-architecture.png`, `figure2-state-machine.png` | `scripts/make-figures.ps1` | Regenerated rather than drawn once by hand |
| `audit/slither-report.txt`, `audit/slither-report.json` | Slither 0.11.6 | Verbatim output, with tool, command, date and exclusions recorded in the header |
| `test/test-output.txt`, `test/gas-report.txt` | `npm test` / `npm run coverage` / `REPORT_GAS=true npm test` | Evidence behind §5.3 of the report |

After the Sepolia deployment, `scripts/fill-report-placeholders.ps1` reads `deployment/deployment-sepolia.json`, replaces the eight bracketed fields in the report, updates the table of contents and exports the PDF, so the report and the deployment record cannot disagree.

## 16. Use of AI

Generative AI tools were used during this project as drafting and review aids: for language editing and structuring of the report, for consistency checks between the report, the contract source, the test output, the audit output and the deployment record, and for reviewing the contract and test code for correctness and style. No AI tool held a key, signed a transaction or ran the deployment; the Sepolia deployment and verification were performed with the author's own wallet and `scripts/deploy.js`. Every technical claim, code excerpt and number in the repository was checked against the corresponding artefact, and the author is responsible for the accuracy, originality and explainability of the submission. The report makes the same statement in its "Use of AI" section, as §13 of the guideline requires.

## Acknowledgements

OpenZeppelin Contracts for `ReentrancyGuard`. Hardhat and its toolbox for compilation, testing, coverage and verification. Etherscan and Sepolia for public test deployment and source verification.



