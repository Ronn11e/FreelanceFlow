// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

interface IFreelanceFlowRelease {
    function release(uint256 orderId) external;
}

/**
 * @title ReentrantFreelancer
 * @notice Test-only helper: a freelancer that tries to re-enter release()
 *         while the release transfer is executing.
 * @dev Used to prove that the nonReentrant guard also protects the release
 *      path, not only the refund path.
 */
contract ReentrantFreelancer {
    IFreelanceFlowRelease public escrow;
    uint256 public orderId;
    bool private _armed;

    function arm(address escrowAddress, uint256 id) external {
        escrow = IFreelanceFlowRelease(escrowAddress);
        orderId = id;
        _armed = true;
    }

    receive() external payable {
        if (_armed) {
            _armed = false;
            escrow.release(orderId);
        }
    }
}
