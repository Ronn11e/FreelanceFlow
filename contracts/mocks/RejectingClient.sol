// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

interface IFreelanceFlowRefund {
    function createOrder(
        address freelancer,
        uint256 deadline,
        bytes32 referenceHash
    ) external payable returns (uint256 orderId);

    function refundAfterDeadline(uint256 orderId) external;
}

/**
 * @title RejectingClient
 * @notice Test-only helper: a contract client that refuses the refund transfer.
 * @dev Used to prove that refundAfterDeadline also checks the return value of
 *      its external call, so a failed refund leaves the order Funded instead of
 *      silently burning the deposit.
 */
contract RejectingClient {
    function createOrder(
        address escrow,
        address freelancer,
        uint256 deadline,
        bytes32 referenceHash
    ) external payable returns (uint256 orderId) {
        orderId = IFreelanceFlowRefund(escrow).createOrder{value: msg.value}(
            freelancer,
            deadline,
            referenceHash
        );
    }

    function refund(address escrow, uint256 orderId) external {
        IFreelanceFlowRefund(escrow).refundAfterDeadline(orderId);
    }

    receive() external payable {
        revert("RejectingClient: ETH refused");
    }
}
