// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

/**
 * @title RejectingReceiver
 * @notice Test-only helper: a freelancer that refuses every Ether transfer.
 * @dev Used to prove that FreelanceFlow checks the return value of its external
 *      call and reverts instead of silently losing the deposit.
 */
contract RejectingReceiver {
    receive() external payable {
        revert("RejectingReceiver: ETH refused");
    }
}
