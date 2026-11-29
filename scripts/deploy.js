const fs = require("node:fs");
const path = require("node:path");
const hre = require("hardhat");

const PROJECT_NAME = "FreelanceFlow";
const STUDENT = "Lin Yirong (21191905)";
const COURSE = "CSIT5760 Blockchain and Smart Contracts";

const NETWORK_LABELS = {
  11155111: "sepolia",
  31337: "localhost",
};

function readCompilerSettings() {
  const buildInfoDir = path.join(__dirname, "..", "artifacts", "build-info");
  if (!fs.existsSync(buildInfoDir)) return {};

  const files = fs.readdirSync(buildInfoDir).filter((file) => file.endsWith(".json"));
  for (const file of files) {
    const info = JSON.parse(fs.readFileSync(path.join(buildInfoDir, file), "utf8"));
    const perSource = Object.values(info.output?.contracts ?? {});
    const found = perSource.some((contracts) => contracts[PROJECT_NAME]);
    if (found) {
      return {
        solcVersion: info.solcVersion,
        solcLongVersion: info.solcLongVersion,
        optimizer: info.input?.settings?.optimizer ?? {},
        evmVersion: info.input?.settings?.evmVersion ?? "default",
      };
    }
  }
  return {};
}

function hardhatVersion() {
  try {
    return require("hardhat/package.json").version;
  } catch {
    return "unknown";
  }
}

function etherscanUrl(chainId, address) {
  if (chainId === 11155111) return `https://sepolia.etherscan.io/address/${address}#code`;
  return "n/a (local network)";
}

function formatRecord(record) {
  const line = "=".repeat(72);
  return [
    line,
    `${PROJECT_NAME} - Deployment Record`,
    line,
    `Student            : ${record.student}`,
    `Course             : ${record.course}`,
    `Network            : ${record.network}`,
    `Chain ID           : ${record.chainId}`,
    `Contract           : ${record.contractName}`,
    `Contract address   : ${record.address}`,
    `Deployer address   : ${record.deployer}`,
    `Deployment tx hash : ${record.transactionHash}`,
    `Block number       : ${record.blockNumber}`,
    `Block timestamp    : ${record.blockTimestamp}`,
    `Compiler version   : ${record.compilerVersion} (${record.solcLongVersion})`,
    `Optimizer          : enabled, runs = ${record.optimizer.runs}`,
    `EVM version        : ${record.evmVersion}`,
    `Constructor args   : none`,
    `Deployment tool    : Hardhat ${record.hardhatVersion}`,
    `Deployed at (UTC)  : ${record.deployedAt}`,
    `Etherscan URL      : ${record.etherscanUrl}`,
    `Verification       : npx hardhat verify --network ${record.network} ${record.address}`,
    line,
    "",
  ].join("\n");
}

async function main() {
  const [deployer] = await hre.ethers.getSigners();
  if (!deployer) {
    throw new Error(
      "No signer available. Set PRIVATE_KEY in .env for a public network, or use --network localhost."
    );
  }

  const network = await hre.ethers.provider.getNetwork();
  const chainId = Number(network.chainId);
  const balance = await hre.ethers.provider.getBalance(deployer.address);

  console.log(`Deploying ${PROJECT_NAME}`);
  console.log(`  network : ${hre.network.name} (chain id ${chainId})`);
  console.log(`  deployer: ${deployer.address}`);
  console.log(`  balance : ${hre.ethers.formatEther(balance)} ETH`);

  const factory = await hre.ethers.getContractFactory(PROJECT_NAME);
  const contract = await factory.deploy();
  const deploymentTx = contract.deploymentTransaction();
  await contract.waitForDeployment();

  const address = await contract.getAddress();
  const receipt = await deploymentTx.wait();
  const block = await hre.ethers.provider.getBlock(receipt.blockNumber);
  const compiler = readCompilerSettings();

  const record = {
    student: STUDENT,
    course: COURSE,
    network: hre.network.name,
    chainId,
    contractName: PROJECT_NAME,
    address,
    deployer: deployer.address,
    transactionHash: receipt.hash,
    blockNumber: receipt.blockNumber,
    blockTimestamp: new Date(block.timestamp * 1000).toISOString(),
    compilerVersion: hre.config.solidity.compilers[0].version,
    solcLongVersion: compiler.solcLongVersion ?? "unknown",
    optimizer: compiler.optimizer ?? { enabled: true, runs: 200 },
    evmVersion: compiler.evmVersion ?? "paris",
    hardhatVersion: hardhatVersion(),
    deployedAt: new Date().toISOString(),
    etherscanUrl: etherscanUrl(chainId, address),
  };

  const deploymentDir = path.join(__dirname, "..", "deployment");
  fs.mkdirSync(deploymentDir, { recursive: true });

  const jsonPath = path.join(deploymentDir, `deployment-${NETWORK_LABELS[chainId] ?? chainId}.json`);
  fs.writeFileSync(jsonPath, `${JSON.stringify(record, null, 2)}\n`, "utf8");

  // Only a Sepolia deployment writes the submission record; local runs must not
  // overwrite it.
  const textName =
    chainId === 11155111
      ? "deployment-information.txt"
      : `deployment-information-${NETWORK_LABELS[chainId] ?? chainId}.txt`;
  const textPath = path.join(deploymentDir, textName);
  fs.writeFileSync(textPath, formatRecord(record), "utf8");

  console.log("");
  console.log(formatRecord(record));
  console.log(`Saved: ${jsonPath}`);
  console.log(`Saved: ${textPath}`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
