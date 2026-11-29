const { expect } = require("chai");
const { ethers } = require("hardhat");
const { loadFixture, time } = require("@nomicfoundation/hardhat-network-helpers");

const ONE_ETH = ethers.parseEther("1");
const DAY = 24 * 60 * 60;
const referenceHash = ethers.keccak256(ethers.toUtf8Bytes("SOW-2026-001"));
const FUNDED = 0n;
const RELEASED = 1n;
const REFUNDED = 2n;

async function deployFixture() {
  const [deployer, client, freelancer, outsider] = await ethers.getSigners();
  const escrow = await ethers.deployContract("FreelanceFlow");
  await escrow.waitForDeployment();
  return { escrow, deployer, client, freelancer, outsider };
}

/**
 * Creates one order and returns its id together with the values used, so that
 * boundary tests can target the exact deadline.
 */
async function createOrder(escrow, client, freelancer, options = {}) {
  const amount = options.amount ?? ONE_ETH;
  const refHash = options.referenceHash ?? referenceHash;
  const deadline = options.deadline ?? (await time.latest()) + 7 * DAY;
  const tx = await escrow
    .connect(client)
    .createOrder(freelancer, deadline, refHash, { value: amount });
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

  return { orderId: created.args.orderId, deadline, amount, refHash, tx, receipt };
}

describe("FreelanceFlow", function () {
  // -------------------------------------------------------------------------
  // Deployment
  // -------------------------------------------------------------------------
  describe("Deployment", function () {
    it("T-D01 deploys with an empty order book and no privileged role", async function () {
      const { escrow } = await loadFixture(deployFixture);

      expect(await escrow.orderCount()).to.equal(0n);

      const functionNames = escrow.interface.fragments
        .filter((fragment) => fragment.type === "function")
        .map((fragment) => fragment.name);
      expect(functionNames).to.not.include("owner");
      expect(functionNames).to.not.include("pause");
      expect(functionNames).to.not.include("upgradeTo");
    });
  });

  // -------------------------------------------------------------------------
  // createOrder: positive
  // -------------------------------------------------------------------------
  describe("createOrder - positive", function () {
    it("T-C01 creates a Funded order, escrows the ETH, and emits OrderCreated", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);

      const deadline = (await time.latest()) + 7 * DAY;
      const tx = escrow.connect(client).createOrder(freelancer.address, deadline, referenceHash, {
        value: ONE_ETH,
      });

      await expect(tx)
        .to.emit(escrow, "OrderCreated")
        .withArgs(1n, client.address, freelancer.address, ONE_ETH, deadline, referenceHash);
      await expect(tx).to.changeEtherBalances([client, escrow], [-ONE_ETH, ONE_ETH]);

      const order = await escrow.getOrder(1n);
      expect(order.client).to.equal(client.address);
      expect(order.freelancer).to.equal(freelancer.address);
      expect(order.amount).to.equal(ONE_ETH);
      expect(order.deadline).to.equal(BigInt(deadline));
      expect(order.referenceHash).to.equal(referenceHash);
      expect(order.status).to.equal(FUNDED);
      expect(await escrow.orderCount()).to.equal(1n);
    });

    it("T-C02 assigns sequential ids and keeps each order independent", async function () {
      const { escrow, client, freelancer, outsider } = await loadFixture(deployFixture);

      const first = await createOrder(escrow, client, freelancer, { amount: ethers.parseEther("0.5") });
      const second = await createOrder(escrow, client, outsider, {
        amount: ethers.parseEther("2"),
        referenceHash: ethers.keccak256(ethers.toUtf8Bytes("SOW-2026-002")),
      });

      expect(first.orderId).to.equal(1n);
      expect(second.orderId).to.equal(2n);
      expect(await escrow.orderCount()).to.equal(2n);

      const order1 = await escrow.getOrder(1n);
      const order2 = await escrow.getOrder(2n);
      expect(order1.freelancer).to.equal(freelancer.address);
      expect(order2.freelancer).to.equal(outsider.address);
      expect(order2.amount).to.equal(ethers.parseEther("2"));
      expect(order2.deadline).to.equal(BigInt(second.deadline));
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(
        ethers.parseEther("2.5")
      );
    });
  });

  // -------------------------------------------------------------------------
  // createOrder: negative / validation
  // -------------------------------------------------------------------------
  describe("createOrder - validation", function () {
    it("T-C03 rejects zero value", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const deadline = (await time.latest()) + DAY;

      await expect(
        escrow.connect(client).createOrder(freelancer.address, deadline, referenceHash, { value: 0 })
      ).to.be.revertedWithCustomError(escrow, "ZeroValue");
    });

    it("T-C04 rejects the zero address as freelancer", async function () {
      const { escrow, client } = await loadFixture(deployFixture);
      const deadline = (await time.latest()) + DAY;

      await expect(
        escrow.connect(client).createOrder(ethers.ZeroAddress, deadline, referenceHash, { value: ONE_ETH })
      ).to.be.revertedWithCustomError(escrow, "ZeroAddress");
    });

    it("T-C05 rejects the client as its own freelancer", async function () {
      const { escrow, client } = await loadFixture(deployFixture);
      const deadline = (await time.latest()) + DAY;

      await expect(
        escrow.connect(client).createOrder(client.address, deadline, referenceHash, { value: ONE_ETH })
      ).to.be.revertedWithCustomError(escrow, "IdenticalParties");
    });

    it("T-C06 rejects a past deadline", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const deadline = (await time.latest()) - 1;

      await expect(
        escrow.connect(client).createOrder(freelancer.address, deadline, referenceHash, { value: ONE_ETH })
      ).to.be.revertedWithCustomError(escrow, "DeadlineNotInFuture");
    });

    it("T-C07 rejects a deadline equal to the current block timestamp", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const deadline = (await time.latest()) + 100;
      await time.setNextBlockTimestamp(deadline);

      await expect(
        escrow.connect(client).createOrder(freelancer.address, deadline, referenceHash, { value: ONE_ETH })
      ).to.be.revertedWithCustomError(escrow, "DeadlineNotInFuture");
    });
  });

  // -------------------------------------------------------------------------
  // Access control
  // -------------------------------------------------------------------------
  describe("Access control", function () {
    it("T-A01 the freelancer cannot release the deposit", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId } = await createOrder(escrow, client, freelancer);

      await expect(escrow.connect(freelancer).release(orderId))
        .to.be.revertedWithCustomError(escrow, "NotClient")
        .withArgs(freelancer.address);
      expect((await escrow.getOrder(orderId)).status).to.equal(FUNDED);
    });

    it("T-A02 an unrelated account cannot release the deposit", async function () {
      const { escrow, client, freelancer, outsider } = await loadFixture(deployFixture);
      const { orderId } = await createOrder(escrow, client, freelancer);

      await expect(escrow.connect(outsider).release(orderId))
        .to.be.revertedWithCustomError(escrow, "NotClient")
        .withArgs(outsider.address);

      expect((await escrow.getOrder(orderId)).status).to.equal(FUNDED);
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(ONE_ETH);
    });

    it("T-A03 the freelancer cannot refund the deposit", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);
      await time.increaseTo(deadline + 1);

      await expect(escrow.connect(freelancer).refundAfterDeadline(orderId))
        .to.be.revertedWithCustomError(escrow, "NotClient")
        .withArgs(freelancer.address);
    });

    it("T-A04 an unrelated account cannot refund the deposit", async function () {
      const { escrow, client, freelancer, outsider } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);
      await time.increaseTo(deadline + 1);

      await expect(escrow.connect(outsider).refundAfterDeadline(orderId))
        .to.be.revertedWithCustomError(escrow, "NotClient")
        .withArgs(outsider.address);
    });
  });

  // -------------------------------------------------------------------------
  // release: positive and boundary
  // -------------------------------------------------------------------------
  describe("release", function () {
    it("T-R01 the client releases before the deadline and the freelancer is paid once", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);
      await time.setNextBlockTimestamp(deadline - 100);

      const tx = escrow.connect(client).release(orderId);
      await expect(tx)
        .to.emit(escrow, "OrderReleased")
        .withArgs(orderId, freelancer.address, ONE_ETH);
      await expect(tx).to.changeEtherBalances([escrow, freelancer], [-ONE_ETH, ONE_ETH]);

      const order = await escrow.getOrder(orderId);
      expect(order.status).to.equal(RELEASED);
      expect(order.amount).to.equal(ONE_ETH);
      expect(order.deadline).to.equal(BigInt(deadline));
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(0n);
    });

    it("T-R02 release one second before the deadline succeeds", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);
      await time.setNextBlockTimestamp(deadline - 1);

      await expect(escrow.connect(client).release(orderId)).to.changeEtherBalances(
        [escrow, freelancer],
        [-ONE_ETH, ONE_ETH]
      );
      expect((await escrow.getOrder(orderId)).status).to.equal(RELEASED);
    });

    it("T-R03 release at exactly the deadline reverts", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);
      await time.setNextBlockTimestamp(deadline);

      await expect(escrow.connect(client).release(orderId))
        .to.be.revertedWithCustomError(escrow, "ReleaseWindowClosed")
        .withArgs(deadline);
      expect((await escrow.getOrder(orderId)).status).to.equal(FUNDED);
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(ONE_ETH);
    });

    it("T-R04 release after the deadline reverts", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);
      await time.increaseTo(deadline + 30 * DAY);

      await expect(escrow.connect(client).release(orderId))
        .to.be.revertedWithCustomError(escrow, "ReleaseWindowClosed")
        .withArgs(deadline);
    });
  });

  // -------------------------------------------------------------------------
  // refundAfterDeadline: positive and boundary
  // -------------------------------------------------------------------------
  describe("refundAfterDeadline", function () {
    it("T-F01 the client refunds after the deadline and receives the deposit back", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);
      await time.increaseTo(deadline + 1);

      const tx = escrow.connect(client).refundAfterDeadline(orderId);
      await expect(tx)
        .to.emit(escrow, "OrderRefunded")
        .withArgs(orderId, client.address, ONE_ETH);
      await expect(tx).to.changeEtherBalances([escrow, client], [-ONE_ETH, ONE_ETH]);

      const order = await escrow.getOrder(orderId);
      expect(order.status).to.equal(REFUNDED);
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(0n);
    });

    it("T-F02 refund at exactly the deadline succeeds", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);
      await time.setNextBlockTimestamp(deadline);

      await expect(escrow.connect(client).refundAfterDeadline(orderId)).to.changeEtherBalances(
        [escrow, client],
        [-ONE_ETH, ONE_ETH]
      );
      expect((await escrow.getOrder(orderId)).status).to.equal(REFUNDED);
    });

    it("T-F03 refund one second before the deadline reverts", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);
      await time.setNextBlockTimestamp(deadline - 1);

      await expect(escrow.connect(client).refundAfterDeadline(orderId))
        .to.be.revertedWithCustomError(escrow, "RefundWindowNotOpen")
        .withArgs(deadline);
      expect((await escrow.getOrder(orderId)).status).to.equal(FUNDED);
    });
  });

  // -------------------------------------------------------------------------
  // State transitions and repetition
  // -------------------------------------------------------------------------
  describe("State and repetition", function () {
    it("T-S01 a released order is terminal: no second release and no refund", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);
      await time.setNextBlockTimestamp(deadline - 100);
      await escrow.connect(client).release(orderId);

      await expect(escrow.connect(client).release(orderId)).to.be.revertedWithCustomError(
        escrow,
        "OrderNotFunded"
      );
      await expect(escrow.connect(client).refundAfterDeadline(orderId)).to.be.revertedWithCustomError(
        escrow,
        "OrderNotFunded"
      );
      await time.increaseTo(deadline + 1);
      await expect(escrow.connect(client).refundAfterDeadline(orderId)).to.be.revertedWithCustomError(
        escrow,
        "OrderNotFunded"
      );
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(0n);
    });

    it("T-S02 a refunded order is terminal: no release and no second refund", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);
      await time.increaseTo(deadline + 1);
      await escrow.connect(client).refundAfterDeadline(orderId);

      await expect(escrow.connect(client).refundAfterDeadline(orderId)).to.be.revertedWithCustomError(
        escrow,
        "OrderNotFunded"
      );
      await expect(escrow.connect(client).release(orderId)).to.be.revertedWithCustomError(
        escrow,
        "OrderNotFunded"
      );
    });

    it("T-S03 settling one order does not affect another open order", async function () {
      const { escrow, client, freelancer, outsider } = await loadFixture(deployFixture);
      const first = await createOrder(escrow, client, freelancer);
      const second = await createOrder(escrow, client, outsider);

      await time.setNextBlockTimestamp(first.deadline - 100);
      await escrow.connect(client).release(first.orderId);

      const order2 = await escrow.getOrder(second.orderId);
      expect(order2.status).to.equal(FUNDED);
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(ONE_ETH);
    });

    it("T-S04 an untouched past-deadline order stays Funded (client inaction locks funds)", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);

      await time.increaseTo(deadline + 365 * DAY);

      const order = await escrow.getOrder(orderId);
      expect(order.status).to.equal(FUNDED);
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(ONE_ETH);
    });
  });

  // -------------------------------------------------------------------------
  // Unknown ids and Ether handling
  // -------------------------------------------------------------------------
  describe("Unknown orders and Ether handling", function () {
    it("T-E01 unknown ids (0 and out of range) revert", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      await createOrder(escrow, client, freelancer);

      await expect(escrow.connect(client).release(0n)).to.be.revertedWithCustomError(
        escrow,
        "UnknownOrder"
      );
      await expect(escrow.connect(client).release(99n))
        .to.be.revertedWithCustomError(escrow, "UnknownOrder")
        .withArgs(99n);
      await expect(escrow.connect(client).refundAfterDeadline(0n)).to.be.revertedWithCustomError(
        escrow,
        "UnknownOrder"
      );
      await expect(escrow.getOrder(42n)).to.be.revertedWithCustomError(escrow, "UnknownOrder");
    });

    it("T-E02 a rejecting freelancer blocks release and leaves the order Funded", async function () {
      const { escrow, client } = await loadFixture(deployFixture);
      const rejecting = await ethers.deployContract("RejectingReceiver");
      await rejecting.waitForDeployment();
      const rejectingAddress = await rejecting.getAddress();

      const { orderId, deadline } = await createOrder(escrow, client, rejectingAddress);
      await time.setNextBlockTimestamp(deadline - 100);

      await expect(escrow.connect(client).release(orderId))
        .to.be.revertedWithCustomError(escrow, "TransferFailed")
        .withArgs(rejectingAddress, ONE_ETH);

      expect((await escrow.getOrder(orderId)).status).to.equal(FUNDED);
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(ONE_ETH);

      // The client can still recover the deposit after the deadline.
      await time.increaseTo(deadline + 1);
      await expect(escrow.connect(client).refundAfterDeadline(orderId)).to.changeEtherBalances(
        [escrow, client],
        [-ONE_ETH, ONE_ETH]
      );
    });

    it("T-E03 a reentrant client cannot obtain a second refund", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const reentrant = await ethers.deployContract("ReentrantClient");
      await reentrant.waitForDeployment();

      const deadline = (await time.latest()) + 7 * DAY;
      await reentrant
        .connect(client)
        .createOrder(await escrow.getAddress(), freelancer.address, deadline, referenceHash, {
          value: ONE_ETH,
        });
      const orderId = await reentrant.orderId();
      await time.increaseTo(deadline);
      await reentrant.armReentrancy(true);

      await expect(reentrant.refund()).to.be.revertedWithCustomError(escrow, "TransferFailed");

      expect((await escrow.getOrder(orderId)).status).to.equal(FUNDED);
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(ONE_ETH);
      expect(await ethers.provider.getBalance(await reentrant.getAddress())).to.equal(0n);
    });

    it("T-E04 the contract rejects plain ETH transfers", async function () {
      const { escrow, client } = await loadFixture(deployFixture);

      await expect(
        client.sendTransaction({ to: await escrow.getAddress(), value: 1n })
      ).to.be.reverted;
    });

    it("T-E05 accepts the minimum non-zero payment of 1 wei", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const deadline = (await time.latest()) + DAY;

      await escrow.connect(client).createOrder(freelancer.address, deadline, referenceHash, { value: 1n });

      const order = await escrow.getOrder(1n);
      expect(order.amount).to.equal(1n);
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(1n);
    });

    it("T-E06 a rejecting client blocks refund and leaves the order Funded", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const rejectingClient = await ethers.deployContract("RejectingClient");
      await rejectingClient.waitForDeployment();
      const escrowAddress = await escrow.getAddress();
      const clientAddress = await rejectingClient.getAddress();
      const deadline = (await time.latest()) + 7 * DAY;

      await rejectingClient
        .connect(client)
        .createOrder(escrowAddress, freelancer.address, deadline, referenceHash, { value: ONE_ETH });
      const orderId = await escrow.orderCount();
      await time.increaseTo(deadline + 1);

      await expect(rejectingClient.refund(escrowAddress, orderId))
        .to.be.revertedWithCustomError(escrow, "TransferFailed")
        .withArgs(clientAddress, ONE_ETH);

      expect((await escrow.getOrder(orderId)).status).to.equal(FUNDED);
      expect(await ethers.provider.getBalance(escrowAddress)).to.equal(ONE_ETH);
    });

    it("T-E07 a reentrant freelancer cannot obtain a second release", async function () {
      const { escrow, client } = await loadFixture(deployFixture);
      const reentrant = await ethers.deployContract("ReentrantFreelancer");
      await reentrant.waitForDeployment();
      const freelancerAddress = await reentrant.getAddress();

      const { orderId, deadline } = await createOrder(escrow, client, freelancerAddress);
      await reentrant.arm(await escrow.getAddress(), orderId);
      await time.setNextBlockTimestamp(deadline - 100);

      await expect(escrow.connect(client).release(orderId))
        .to.be.revertedWithCustomError(escrow, "TransferFailed")
        .withArgs(freelancerAddress, ONE_ETH);

      expect((await escrow.getOrder(orderId)).status).to.equal(FUNDED);
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(ONE_ETH);
      expect(await ethers.provider.getBalance(freelancerAddress)).to.equal(0n);
    });
  });

  // -------------------------------------------------------------------------
  // Auditability
  // -------------------------------------------------------------------------
  describe("Event auditability", function () {
    it("T-V01 a third party can reconstruct an order from public events", async function () {
      const { escrow, client, freelancer } = await loadFixture(deployFixture);
      const { orderId, deadline } = await createOrder(escrow, client, freelancer);
      await time.setNextBlockTimestamp(deadline - 100);
      await escrow.connect(client).release(orderId);

      const created = await escrow.queryFilter(escrow.filters.OrderCreated(orderId));
      const released = await escrow.queryFilter(escrow.filters.OrderReleased(orderId));
      expect(created).to.have.lengthOf(1);
      expect(released).to.have.lengthOf(1);

      expect(created[0].args.client).to.equal(client.address);
      expect(created[0].args.freelancer).to.equal(freelancer.address);
      expect(created[0].args.amount).to.equal(ONE_ETH);
      expect(created[0].args.deadline).to.equal(BigInt(deadline));
      expect(created[0].args.referenceHash).to.equal(referenceHash);
      expect(released[0].args.freelancer).to.equal(freelancer.address);
      expect(released[0].args.amount).to.equal(ONE_ETH);
    });
  });
});

