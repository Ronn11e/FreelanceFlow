# Deployment records

`npm run deploy:sepolia` writes two files here:

- `deployment-sepolia.json` — machine-readable record (network, chain ID, address,
  deployer, transaction hash, block number and timestamp, compiler, optimizer,
  EVM version, tool, Etherscan URL).
- `deployment-information.txt` — the human-readable record required by the
  submission checklist.

`npm run deploy:local` writes the same pair for a local Hardhat node
(`deployment-localhost.json` and `deployment-information-localhost.txt`). It
never overwrites `deployment-information.txt`, so the Sepolia record stays
intact; delete the localhost files before packaging the submission.

The deployment script is `scripts/deploy.js`. Verification is a separate step:

```bash
npx hardhat verify --network sepolia <CONTRACT_ADDRESS>
```
