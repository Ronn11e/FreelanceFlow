// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

interface IFreelanceFlow {
    function createOrder(
        address freelancer,
        uint256 deadline,
        bytes32 referenceHash
    ) external payable returns (uint256 orderId);

    function refundAfterDeadline(uint256 orderId) external;
}

/**
 * @title ReentrantClient
 * @notice Test-only helper: a contract client that tries to re-enter
 *         refundAfterDeadline while the refund transfer is executing.
 * @dev Used to prove that ReentrancyGuard plus checks-effects-interactions
 *      reject the nested call and leave state and balances untouched.
 */
contract ReentrantClient {
    IFreelanceFlow public escrow;
    uint256 public orderId;
    bool private _reenter;

    function createOrder(
        address escrowAddress,
        address freelancer,
        uint256 deadline,
        bytes32 referenceHash
    ) external payable returns (uint256) {
        escrow = IFreelanceFlow(escrowAddress);
        orderId = escrow.createOrder{value: msg.value}(freelancer, deadline, referenceHash);
        return orderId;
    }

    function armReentrancy(bool enabled) external {
        _reenter = enabled;
    }

    function refund() external {
        escrow.refundAfterDeadline(orderId);
    }

    receive() external payable {
        if (_reenter) {
            _reenter = false;
            escrow.refundAfterDeadline(orderId);
        }
    }
}

