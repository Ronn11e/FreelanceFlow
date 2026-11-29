// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/**
 * @title FreelanceFlow
 * @author Lin Yirong (21191905), CSIT5760 Individual Project
 * @notice A one-order-per-record native-ETH escrow between a client and a named
 *         freelancer. The client funds the order; before the deadline only the
 *         client can release the funds to the freelancer; at or after the
 *         deadline only the client can refund the deposit. Nothing executes
 *         automatically.
 * @dev Design notes:
 *      - There is no owner, administrator, pause role, or upgrade path. Access
 *        control is evaluated per order (msg.sender == order.client).
 *      - Orders move through the terminal lifecycle
 *        Funded -> Released, or Funded -> Refunded. Both terminal states are
 *        final: no reversal, no second payout.
 *      - Checks-effects-interactions ordering plus OpenZeppelin ReentrancyGuard
 *        protect the two payout paths.
 *      - Only parties, amount, deadline, status and an opaque bytes32 reference hash
 *        are stored on-chain. The reference hash must not contain personal or
 *        confidential data.
 *      - The contract never holds ETH outside an open order: there is no
 *        receive/fallback function, so plain transfers are rejected.
 */
contract FreelanceFlow is ReentrancyGuard {
    // ---------------------------------------------------------------------
    // Types
    // ---------------------------------------------------------------------

    /// @notice Lifecycle states of a single escrow order.
    /// @dev Funded is the zero value, but an order only exists after creation,
    ///      and existence is checked through the client address, never the enum.
    enum Status {
        Funded,
        Released,
        Refunded
    }

    /// @notice One native-ETH escrow order.
    struct Order {
        address client; // payer and only authorised caller of release/refund
        address freelancer; // payee of a released order
        uint256 amount; // wei held for this order
        uint256 deadline; // unix seconds; release < deadline <= refund
        bytes32 referenceHash; // opaque, non-sensitive reference hash
        Status status; // Funded (0), Released (1), Refunded (2)
    }

    // ---------------------------------------------------------------------
    // Storage
    // ---------------------------------------------------------------------

    /// @notice Number of orders ever created; also the latest order id.
    /// @dev Ids are monotonically increasing and start at 1, so id 0 is never
    ///      a valid order.
    uint256 public orderCount;

    /// @dev orderId => order. Private; read through getOrder.
    mapping(uint256 orderId => Order order) private _orders;

    // ---------------------------------------------------------------------
    // Events
    // ---------------------------------------------------------------------

    /// @notice Emitted when a client funds a new order.
    event OrderCreated(
        uint256 indexed orderId,
        address indexed client,
        address indexed freelancer,
        uint256 amount,
        uint256 deadline,
        bytes32 referenceHash
    );

    /// @notice Emitted when the client releases the deposit to the freelancer.
    event OrderReleased(uint256 indexed orderId, address indexed freelancer, uint256 amount);

    /// @notice Emitted when the client recovers the deposit after the deadline.
    event OrderRefunded(uint256 indexed orderId, address indexed client, uint256 amount);

    // ---------------------------------------------------------------------
    // Errors
    // ---------------------------------------------------------------------

    /// @notice A required address argument was the zero address.
    error ZeroAddress();

    /// @notice Client and freelancer must be two distinct accounts.
    error IdenticalParties();

    /// @notice An order must be funded with a non-zero amount of wei.
    error ZeroValue();

    /// @notice The deadline must lie strictly in the future.
    error DeadlineNotInFuture();

    /// @notice No order exists under the supplied id.
    error UnknownOrder(uint256 orderId);

    /// @notice The caller is not the client of this order.
    error NotClient(address caller);

    /// @notice The order is not in the Funded state.
    error OrderNotFunded(uint256 orderId);

    /// @notice release() was called at or after the deadline.
    error ReleaseWindowClosed(uint256 deadline);

    /// @notice refundAfterDeadline() was called before the deadline.
    error RefundWindowNotOpen(uint256 deadline);

    /// @notice The Ether transfer to the recipient failed.
    error TransferFailed(address recipient, uint256 amount);

    // ---------------------------------------------------------------------
    // External functions
    // ---------------------------------------------------------------------

    /**
     * @notice Creates a funded escrow order and escrows msg.value for `freelancer`.
     * @dev Reverts on a zero freelancer, a freelancer equal to the client, a
     *      zero value, or a deadline that is not strictly in the future.
     * @param freelancer Address that receives the deposit on release.
     * @param deadline Unix timestamp at which the release window closes and the
     *        refund window opens.
     * @param referenceHash Opaque bytes32 reference hash (for example a hash of an
     *        off-chain statement of work). Must not contain personal data.
     * @return orderId The id assigned to the new order.
     */
    function createOrder(
        address freelancer,
        uint256 deadline,
        bytes32 referenceHash
    ) external payable returns (uint256 orderId) {
        if (freelancer == address(0)) revert ZeroAddress();
        if (freelancer == msg.sender) revert IdenticalParties();
        if (msg.value == 0) revert ZeroValue();
        if (deadline <= block.timestamp) revert DeadlineNotInFuture();

        orderId = ++orderCount;
        _orders[orderId] = Order({
            client: msg.sender,
            freelancer: freelancer,
            amount: msg.value,
            deadline: deadline,
            referenceHash: referenceHash,
            status: Status.Funded
        });

        emit OrderCreated(orderId, msg.sender, freelancer, msg.value, deadline, referenceHash);
    }

    /**
     * @notice Releases the escrowed deposit to the freelancer.
     * @dev Client-only, Funded-only, and strictly before the deadline. The
     *      status is written to Released before the external call (checks-
     *      effects-interactions) and the function is non-reentrant, so a
     *      recipient cannot obtain a second payout.
     * @param orderId Id of the order to release.
     */
    function release(uint256 orderId) external nonReentrant {
        Order storage order = _getOrder(orderId);
        if (msg.sender != order.client) revert NotClient(msg.sender);
        if (order.status != Status.Funded) revert OrderNotFunded(orderId);
        if (block.timestamp >= order.deadline) revert ReleaseWindowClosed(order.deadline);

        order.status = Status.Released;
        uint256 amount = order.amount;
        address freelancer = order.freelancer;

        (bool success, ) = payable(freelancer).call{value: amount}("");
        if (!success) revert TransferFailed(freelancer, amount);

        emit OrderReleased(orderId, freelancer, amount);
    }

    /**
     * @notice Refunds the escrowed deposit to the client after the deadline.
     * @dev Client-only, Funded-only, and at or after the deadline. The refund
     *      is never automatic: the client must submit this transaction.
     * @param orderId Id of the order to refund.
     */
    function refundAfterDeadline(uint256 orderId) external nonReentrant {
        Order storage order = _getOrder(orderId);
        if (msg.sender != order.client) revert NotClient(msg.sender);
        if (order.status != Status.Funded) revert OrderNotFunded(orderId);
        if (block.timestamp < order.deadline) revert RefundWindowNotOpen(order.deadline);

        order.status = Status.Refunded;
        uint256 amount = order.amount;
        address client = order.client;

        (bool success, ) = payable(client).call{value: amount}("");
        if (!success) revert TransferFailed(client, amount);

        emit OrderRefunded(orderId, client, amount);
    }

    // ---------------------------------------------------------------------
    // Views
    // ---------------------------------------------------------------------

    /**
     * @notice Returns the stored order.
     * @param orderId Id of the order to read.
     * @return The order record (parties, amount, deadline, reference hash, status).
     */
    function getOrder(uint256 orderId) external view returns (Order memory) {
        return _getOrder(orderId);
    }

    // ---------------------------------------------------------------------
    // Internal functions
    // ---------------------------------------------------------------------

    /// @dev Loads an existing order or reverts with UnknownOrder.
    function _getOrder(uint256 orderId) private view returns (Order storage order) {
        order = _orders[orderId];
        if (order.client == address(0)) revert UnknownOrder(orderId);
    }
}


