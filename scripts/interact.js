const hre = require("hardhat");

const STATUS_LABELS = ["Funded", "Released", "Refunded"];

function requireEnv(name) {
  const value = process.env[name];
  if (!value) throw new Error(`Missing required environment variable: ${name}`);
  return value;
}

async function printOrder(escrow, orderId) {
  const order = await escrow.getOrder(orderId);
  if (order.client === hre.ethers.ZeroAddress) {
    console.log(`Order ${orderId} does not exist.`);
    return;
  }
  console.log(`Order ${orderId}`);
  console.log(`  client     : ${order.client}`);
  console.log(`  freelancer : ${order.freelancer}`);
  console.log(`  amount     : ${hre.ethers.formatEther(order.amount)} ETH`);
  console.log(`  deadline   : ${new Date(Number(order.deadline) * 1000).toISOString()}`);
  console.log(`  referenceHash  : ${order.referenceHash}`);
  console.log(`  status     : ${STATUS_LABELS[Number(order.status)]}`);
}

async function main() {
  const address = requireEnv("CONTRACT_ADDRESS");
  const action = (process.env.ACTION || "show").toLowerCase();
  const orderId = BigInt(process.env.ORDER_ID || "1");

  const [signer] = await hre.ethers.getSigners();
  const network = await hre.ethers.provider.getNetwork();
  const escrow = await hre.ethers.getContractAt("FreelanceFlow", address, signer);

  console.log(`Contract : ${address}`);
  console.log(`Network  : ${hre.network.name} (chain id ${Number(network.chainId)})`);
  console.log(`Signer   : ${signer.address}`);
  console.log("");

  if (action === "show") {
    await printOrder(escrow, orderId);
    return;
  }

  if (action === "create") {
    const freelancer = requireEnv("FREELANCER_ADDRESS");
    const amount = hre.ethers.parseEther(process.env.AMOUNT_ETH || "0.01");
    const deadlineMinutes = Number(process.env.DEADLINE_MINUTES || "60");
    const latest = await hre.ethers.provider.getBlock("latest");
    const deadline = BigInt(latest.timestamp + deadlineMinutes * 60);
    const referenceHash =
      process.env.REFERENCE_HASH ||
      hre.ethers.keccak256(hre.ethers.toUtf8Bytes(`SOW-${Date.now()}`));

    const tx = await escrow.createOrder(freelancer, deadline, referenceHash, { value: amount });
    const receipt = await tx.wait();
    const created = receipt.logs
      .map((log) => {
        try {
          return escrow.interface.parseLog(log);
        } catch {
          return null;
        }
      })
      .find((parsed) => parsed && parsed.name === "OrderCreated");

    console.log(`createOrder confirmed in ${receipt.hash}`);
    console.log(`  orderId    : ${created.args.orderId}`);
    console.log(`  amount     : ${hre.ethers.formatEther(amount)} ETH`);
    console.log(`  deadline   : ${new Date(Number(deadline) * 1000).toISOString()}`);
    return;
  }

  if (action === "release" || action === "refund") {
    await printOrder(escrow, orderId);
    const tx =
      action === "release"
        ? await escrow.release(orderId)
        : await escrow.refundAfterDeadline(orderId);
    const receipt = await tx.wait();
    console.log("");
    console.log(`${action} confirmed in ${receipt.hash}`);
    await printOrder(escrow, orderId);
    return;
  }

  throw new Error(`Unknown ACTION "${action}". Use show, create, release, or refund.`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

