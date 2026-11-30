"""Build the CSIT5760 final report by filling the official template with the
actual FreelanceFlow implementation, test, audit and deployment evidence.

Run with the report venv:
    C:\\Users\\...\\rptvenv\\Scripts\\python.exe report\\build_report.py
"""

import copy
import os

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph

ROOT = r"E:\IT-SEM3\ip\FreelanceFlow"
TEMPLATE = r"E:\IT-SEM3\ip\CSIT5760_Final_Project_Report_Template.docx"
OUT = os.path.join(ROOT, "report", "CSIT5760_Final_Project_Report_LinYirong_21191905.docx")
FIG1 = os.path.join(ROOT, "report", "figures", "figure1-architecture.png")
FIG2 = os.path.join(ROOT, "report", "figures", "figure2-state-machine.png")
CONTRACT_SRC = os.path.join(ROOT, "contracts", "FreelanceFlow.sol")
CONFIG_SRC = os.path.join(ROOT, "hardhat.config.js")
DEPLOY_SRC = os.path.join(ROOT, "scripts", "deploy.js")
TEST_SRC = os.path.join(ROOT, "test", "FreelanceFlow.test.js")
SLITHER_SRC = os.path.join(ROOT, "audit", "slither-report.txt")

BODY_FONT = "Aptos"
CODE_FONT = "Consolas"
CODE_SIZE = 7.2
BODY_SIZE = 10.5

# ---------------------------------------------------------------------------
# low level helpers
# ---------------------------------------------------------------------------


def iter_body(parent):
    for child in parent.element.body.iterchildren():
        tag = child.tag.split("}")[1]
        if tag == "p":
            yield "p", Paragraph(child, parent)
        elif tag == "tbl":
            yield "tbl", Table(child, parent)


def body_cursor(doc):
    """Return the last body element (used as an insertion anchor)."""
    return list(doc.element.body.iterchildren())[-2]


def insert_after(element, anchor):
    anchor.addnext(element)


def set_run_font(run, size=None, bold=None, font=None, italic=None, color=None):
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if font is not None:
        run.font.name = font
        run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    if color is not None:
        run.font.color.rgb = RGBColor(*color)


def fill_paragraph(p, text, style=None, size=BODY_SIZE, align="justify"):
    if style is not None:
        p.style = style
    for run in list(p.runs):
        run._element.getparent().remove(run._element)
    parts = text.split("||")
    lead = p.add_run(parts[0] + (" " if len(parts) > 1 else ""))
    set_run_font(lead, size=size, bold=(len(parts) > 1))
    if len(parts) > 1:
        rest = p.add_run(parts[1])
        set_run_font(rest, size=size)
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.08
    if align == "justify":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p


def new_paragraph(doc, text, style="Body Text", size=BODY_SIZE, align="justify"):
    p = doc.add_paragraph(style=style)
    fill_paragraph(p, text, style=style, size=size, align=align)
    return p


def shade_cell(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def set_cell_margins(cell, top=60, bottom=60, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for tag, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        node = OxmlElement(f"w:{tag}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        mar.append(node)
    tcPr.append(mar)


def set_table_borders(table, color="BFC7D2", size=4):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        node = OxmlElement(f"w:{edge}")
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), str(size))
        node.set(qn("w:space"), "0")
        node.set(qn("w:color"), color)
        borders.append(node)
    tblPr.append(borders)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    node = OxmlElement("w:tblHeader")
    node.set(qn("w:val"), "true")
    trPr.append(node)


def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    node = OxmlElement("w:cantSplit")
    node.set(qn("w:val"), "true")
    trPr.append(node)


def set_widths(table, widths_cm):
    table.autofit = False
    tblPr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    for idx, width in enumerate(widths_cm):
        for row in table.rows:
            if idx < len(row.cells):
                row.cells[idx].width = Cm(width)
        table.columns[idx].width = Cm(width)


def write_cell(cell, text, size=8.4, bold=False, align="left"):
    for p in list(cell.paragraphs):
        for run in list(p.runs):
            run._element.getparent().remove(run._element)
    p = cell.paragraphs[0]
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold)
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 0.95
    p.alignment = (
        WD_ALIGN_PARAGRAPH.LEFT if align == "left" else WD_ALIGN_PARAGRAPH.CENTER
    )


def fill_table(table, header, rows, widths, size=8.4, header_size=8.4, shade="E9EEF6"):
    while len(table.rows) < 2:
        table._tbl.append(copy.deepcopy(table.rows[-1]._tr))
    while len(table.rows) > 1 + len(rows):
        tr = table.rows[-1]._tr
        tr.getparent().remove(tr)
    while len(table.rows) < 1 + len(rows):
        table._tbl.append(copy.deepcopy(table.rows[-1]._tr))

    for idx, text in enumerate(header):
        if idx < len(table.rows[0].cells):
            write_cell(table.rows[0].cells[idx], text, size=header_size, bold=True)
            shade_cell(table.rows[0].cells[idx], shade)
            for p in table.rows[0].cells[idx].paragraphs:
                p.paragraph_format.keep_with_next = True

    for r, values in enumerate(rows, start=1):
        row = table.rows[r]
        no_split(row)
        for c, value in enumerate(values):
            if c < len(row.cells):
                write_cell(row.cells[c], str(value), size=size)

    repeat_header(table.rows[0])
    set_widths(table, widths)
    set_table_borders(table)


def add_code_box(doc, anchor, lines, size=CODE_SIZE):
    table = doc.add_table(rows=1, cols=1)
    cell = table.rows[0].cells[0]
    shade_cell(cell, "F7F8FA")
    set_cell_margins(cell, top=120, bottom=120, left=160, right=120)
    set_table_borders(table, color="D5DAE2", size=4)
    set_widths(table, [16.6])
    cell.width = Cm(16.6)

    for idx, line in enumerate(lines):
        p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
        run = p.add_run(line.replace("\t", "    ") if line else "")
        set_run_font(run, size=size, font=CODE_FONT)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    insert_after(table._tbl, anchor)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)
    insert_after(spacer._p, table._tbl)
    return spacer._p


def add_new_table(doc, anchor, header, rows, widths, size=8.4, header_size=8.4):
    table = doc.add_table(rows=1 + len(rows), cols=len(header))
    table.style = "Table Grid"
    fill_table(table, header, rows, widths, size=size, header_size=header_size)
    insert_after(table._tbl, anchor)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)
    insert_after(spacer._p, table._tbl)
    return spacer._p


def add_figure(doc, anchor, path, width_cm, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(path, width=Cm(width_cm))
    insert_after(p._p, anchor)

    cap = doc.add_paragraph(style="Caption")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = cap.add_run(caption)
    set_run_font(run, size=9, bold=True)
    cap.paragraph_format.space_after = Pt(10)
    insert_after(cap._p, p._p)
    return cap._p


BLOCK_RENDERERS = {}


def render_blocks(doc, cursor, blocks):
    for block in blocks:
        kind = block[0]
        if kind == "p":
            p = new_paragraph(doc, block[1])
            insert_after(p._p, cursor)
            cursor = p._p
        elif kind == "h3":
            p = new_paragraph(doc, block[1], style="Heading 3", size=11.5, align="left")
            insert_after(p._p, cursor)
            cursor = p._p
        elif kind == "bullets":
            for item in block[1]:
                p = new_paragraph(doc, item, style="List Bullet")
                p.paragraph_format.space_after = Pt(3)
                insert_after(p._p, cursor)
                cursor = p._p
        elif kind == "numbers":
            for item in block[1]:
                p = new_paragraph(doc, item, style="List Number")
                p.paragraph_format.space_after = Pt(3)
                insert_after(p._p, cursor)
                cursor = p._p
        elif kind == "code":
            cursor = add_code_box(doc, cursor, block[1], size=block[2] if len(block) > 2 else CODE_SIZE)
        elif kind == "table":
            cursor = add_new_table(doc, cursor, block[1], block[2], block[3], size=block[4] if len(block) > 4 else 8.4)
        elif kind == "img":
            cursor = add_figure(doc, cursor, block[1], block[2], block[3])
        elif kind == "caption":
            p = new_paragraph(doc, block[1], style="Caption", size=9, align="center")
            insert_after(p._p, cursor)
            cursor = p._p
        elif kind == "note":
            p = new_paragraph(doc, block[1], size=9.2)
            for run in p.runs:
                set_run_font(run, size=9.2, italic=True, color=(90, 98, 110))
            insert_after(p._p, cursor)
            cursor = p._p
    return cursor


def read_lines(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read().replace("\r\n", "\n").split("\n")


# ---------------------------------------------------------------------------
# content
# ---------------------------------------------------------------------------

TITLE_ROWS = {
    "Project title": "FreelanceFlow: A Smart Contract Escrow for Digital Freelance Services",
    "Student name": "Lin Yirong",
    "Student ID": "21191905",
    "Instructor": "RAJKHOWA, Pritom",
    "Submission date": "30 November 2026",
    "Repository URL": "[[REPO_URL]]",
    "Testnet / network": "Ethereum Sepolia (chain ID 11155111, test ETH only)",
}

OBJECTIVE_ROWS = [
    ("O1", "Create a funded native-ETH escrow order for a named freelancer.",
     "createOrder stores the order as Funded, escrows msg.value, emits OrderCreated; zero value, zero address, identical parties and non-future deadlines are rejected.",
     "Met — T-C01, T-C02, T-C03–T-C07"),
    ("O2", "Enforce the lifecycle Funded -> Released or Funded -> Refunded with no reversal and no second payout.",
     "release requires msg.sender == client and t < deadline; refundAfterDeadline requires the same caller and t >= deadline; terminal states reject everything else.",
     "Met — T-R01–T-R04, T-F01–T-F03, T-S01, T-S02"),
    ("O3", "Emit public events and keep state sufficient for independent audit.",
     "OrderCreated, OrderReleased and OrderRefunded carry the fields a third party needs to rebuild an order from logs alone.",
     "Met — T-V01, T-C01, T-R01, T-F01"),
    ("O4", "Test, review, deploy and verify the contract on a public testnet.",
     "31 automated tests pass at 100% coverage of the contract, a security review is recorded, and the source is deployed and verified on Sepolia.",
     "Met — §4, §5, §6, Appendix D/E"),
]

ROLE_ROWS = [
    ("Client", "Creates and funds the order; the only account that can call release or refundAfterDeadline.",
     "msg.sender == order.client, checked on both payout paths.", "T-A01–T-A04"),
    ("Freelancer", "Passive payee: receives the deposit on release. Cannot release, refund or reclaim.",
     "No role check grants the payee any write right.", "T-A01, T-A03"),
    ("Any third party", "Read-only: getOrder and event logs.",
     "No write function is exposed without an order-level authorisation.", "T-A02, T-A04, T-V01"),
    ("Owner / admin", "No such role exists in the contract.",
     "No Ownable, AccessControl, pause or upgrade path is inherited.", "T-D01"),
    ("Deployer", "No privilege after deployment; the deployer is not an owner and cannot move funds.",
     "Deployment only registers the bytecode.", "T-D01, contract review"),
]

STORAGE_ROWS = [
    ("orderCount", "uint256", "Monotonic counter; also the id of the newest order.", "Ids start at 1, so id 0 is never valid."),
    ("_orders", "mapping(uint256 => Order)", "Order book keyed by orderId.", "Private; read only through getOrder."),
    ("Order.client", "address", "Payer and the only authorised caller.", "Doubles as the existence flag."),
    ("Order.freelancer", "address", "Payee on release.", "May be a contract; must accept ETH."),
    ("Order.amount", "uint256", "Wei escrowed for this order.", "Equals msg.value at creation."),
    ("Order.deadline", "uint256", "Unix seconds; release window closes here.", "Strictly in the future at creation."),
    ("Order.referenceHash", "bytes32", "Opaque hash of an off-chain statement of work.", "Must not encode personal data."),
    ("Order.status", "enum Status", "Funded (0), Released (1), Refunded (2).", "Released and Refunded are terminal."),
]

EVENT_ROWS = [
    ("OrderCreated", "orderId, client, freelancer (indexed); amount, deadline, referenceHash",
     "createOrder", "Full order header, so history can be rebuilt without storage reads."),
    ("OrderReleased", "orderId, freelancer (indexed); amount",
     "release", "Proof that the single authorised payout happened."),
    ("OrderRefunded", "orderId, client (indexed); amount",
     "refundAfterDeadline", "Proof that the deposit returned to the client."),
]

STACK_ROWS = [
    ("Solidity", "0.8.24", "Contract language",
     "Checked arithmetic, custom errors, and a compiler version that is still widely supported."),
    ("Hardhat", "2.30.0", "Compile, test, deploy, verify",
     "Deterministic build pipeline; tests and deployment use one configuration file."),
    ("@nomicfoundation/hardhat-toolbox", "5.0.0", "Test and tooling bundle",
     "ethers v6, Chai matchers, network helpers, gas reporter, coverage and verify in one dependency."),
    ("@openzeppelin/contracts", "5.0.2", "ReentrancyGuard",
     "Audited guard; the only third-party code inside the deployed contract."),
    ("ethers.js", "6.17.0", "Script and test client",
     "Ships with the toolbox; typed contract objects in scripts and tests."),
    ("Node.js / npm", "22.23.2 / 10.9.8", "Runtime and package manager",
     "LTS runtime; lockfile pins the full dependency tree."),
    ("MetaMask", "current browser build", "Signing wallet",
     "Signs Sepolia transactions with a test-only account."),
    ("Ethereum Sepolia", "chain ID 11155111", "Public test network",
     "Approved testnet; no real value is moved."),
    ("Etherscan (Sepolia)", "current", "Source verification and inspection",
     "Independent proof that deployed bytecode matches the submitted source."),
    ("Slither", "0.11.6", "Static analysis",
     "102 detectors plus printers; findings interpreted rather than pasted."),
]

INTERFACE_HEADER = ["Item", "Caller / access", "Inputs / outputs", "State change / event", "Revert conditions"]
INTERFACE_ROWS = [
    ("createOrder", "Client (msg.sender); payable", "in: freelancer, deadline, referenceHash; out: orderId",
     "Writes Order.status = Funded, amount = msg.value; emits OrderCreated",
     "ZeroAddress, IdenticalParties, ZeroValue, DeadlineNotInFuture"),
    ("release", "Client of that order only", "in: orderId",
     "status -> Released; ETH to freelancer; emits OrderReleased",
     "UnknownOrder, NotClient, OrderNotFunded, ReleaseWindowClosed, TransferFailed"),
    ("refundAfterDeadline", "Client of that order only", "in: orderId",
     "status -> Refunded; ETH to the client; emits OrderRefunded",
     "UnknownOrder, NotClient, OrderNotFunded, RefundWindowNotOpen, TransferFailed"),
    ("getOrder", "Any caller (view)", "in: orderId; out: Order struct",
     "No state change", "UnknownOrder"),
    ("Status (enum)", "Internal type", "Funded = 0, Released = 1, Refunded = 2",
     "Stored inside Order; terminal values block further settlement", "-"),
    ("Order (struct)", "Internal type", "client, freelancer, amount, deadline, referenceHash, status",
     "Occupies five storage slots (160 bytes)"+"", "-"),
    ("OrderCreated", "Emitted by createOrder", "indexed orderId, client, freelancer; amount, deadline, referenceHash",
     "Log entry", "-"),
    ("OrderReleased", "Emitted by release", "indexed orderId, freelancer; amount",
     "Log entry", "-"),
    ("OrderRefunded", "Emitted by refundAfterDeadline", "indexed orderId, client; amount",
     "Log entry", "-"),
    ("nonReentrant", "Modifier on both payout paths", "From OpenZeppelin ReentrancyGuard 5.0.2",
     "Blocks nested entry; guard state is restored on exit", "ReentrancyGuardReentrantCall"),
    ("Custom errors", "Declared at file scope of the contract", "ZeroAddress, IdenticalParties, ZeroValue, DeadlineNotInFuture, UnknownOrder, NotClient, OrderNotFunded, ReleaseWindowClosed, RefundWindowNotOpen, TransferFailed",
     "Revert reason without string storage", "Reverts with the named error and its arguments"),
]

DEPLOY_CONFIG_HEADER = ["Setting", "Value"]
DEPLOY_CONFIG_ROWS = [
    ("Network / chain ID", "Ethereum Sepolia / 11155111 (approved test network)"),
    ("Contract name / file", "FreelanceFlow / contracts/FreelanceFlow.sol"),
    ("Compiler", "solc 0.8.24 (full long version recorded in the build-info file)"),
    ("Optimizer", "enabled, runs = 200"),
    ("EVM version", "paris (no PUSH0, so the bytecode runs on any post-Merge EVM)"),
    ("Constructor arguments", "none"),
    ("Third-party code", "@openzeppelin/contracts 5.0.2 — ReentrancyGuard only"),
    ("Deployment tool", "Hardhat 2.30.0; scripts/deploy.js writes the deployment record"),
    ("Deployer wallet", "Dedicated test-only EOA funded from a Sepolia faucet"),
    ("Deployment date / time", "[[DEPLOYED_AT]]"),
    ("Verification command", "npx hardhat verify --network sepolia 0x042B2FC847A82202f4cBEAC638f1d38FCda062b1"),
]

DEPLOY_INFO_HEADER = ["Contract", "Address", "Tx hash / block", "Verified URL"]
DEPLOY_INFO_ROWS = [
    ("FreelanceFlow", "[[CONTRACT_ADDRESS]]", "[[TX_HASH]]\nblock [[BLOCK_NUMBER]]", "[[ETHERSCAN_URL]]"),
]

TEST_ENV_ROWS = [
    ("Test framework", "Hardhat 2.30.0 with Mocha + Chai matchers (hardhat-toolbox 5.0.0)"),
    ("Network", "In-process Hardhat Network, chain ID 31337; no fork, no external dependency"),
    ("Accounts", "Four signers per fixture: deployer, client, freelancer, outsider"),
    ("Time control", "hardhat-network-helpers: time.latest, time.increaseTo, time.setNextBlockTimestamp"),
    ("Isolation", "loadFixture resets the chain snapshot before every test"),
    ("Mocks", "RejectingReceiver, RejectingClient, ReentrantClient, ReentrantFreelancer (test-only)"),
    ("Commands", "npm test; npm run coverage; $env:REPORT_GAS=\"true\"; npm test"),
    ("Data", "Order 1: 1 ETH, deadline + 7 days, referenceHash = keccak256(\"SOW-2026-001\")"),
]

TEST_HEADER = ["Test ID", "Purpose / precondition", "Steps / input", "Expected / actual", "Status"]
TEST_ROWS = [
    ("T-D01", "Deployment leaves an empty order book and no privileged role.",
     "Deploy; read orderCount; inspect the ABI for owner/pause/upgradeTo.",
     "orderCount = 0 and none of those functions exist. Actual: same.", "Pass"),
    ("T-C01", "Valid creation escrows ETH and emits a complete event.",
     "client -> createOrder(freelancer, now+7d, hash) with 1 ETH.",
     "Funded, escrow +1 ETH, OrderCreated with all six fields. Actual: same.", "Pass"),
    ("T-C02", "Sequential ids and independent records.",
     "Create two orders of 0.5 and 2 ETH for different payees.",
     "ids 1 and 2, independent fields, escrow holds 2.5 ETH. Actual: same.", "Pass"),
    ("T-C03", "Zero payment is rejected.",
     "createOrder with msg.value = 0.",
     "Revert ZeroValue. Actual: revert ZeroValue.", "Pass"),
    ("T-C04", "Zero freelancer address is rejected.",
     "createOrder(0x0, ...).",
     "Revert ZeroAddress. Actual: revert ZeroAddress.", "Pass"),
    ("T-C05", "Client cannot name itself as payee.",
     "createOrder(client.address, ...).",
     "Revert IdenticalParties. Actual: revert IdenticalParties.", "Pass"),
    ("T-C06", "Past deadline is rejected.",
     "deadline = latest - 1.",
     "Revert DeadlineNotInFuture. Actual: same.", "Pass"),
    ("T-C07", "Boundary: deadline == block timestamp is rejected.",
     "setNextBlockTimestamp(deadline) then create with that deadline.",
     "Revert DeadlineNotInFuture (requires strictly future). Actual: same.", "Pass"),
    ("T-A01", "Freelancer cannot release.",
     "Order open; freelancer calls release(orderId).",
     "Revert NotClient(freelancer); status stays Funded. Actual: same.", "Pass"),
    ("T-A02", "Unrelated account cannot release.",
     "outsider calls release(orderId).",
     "Revert NotClient(outsider); status and escrow unchanged. Actual: same.", "Pass"),
    ("T-A03", "Freelancer cannot refund.",
     "Past deadline; freelancer calls refundAfterDeadline.",
     "Revert NotClient(freelancer). Actual: same.", "Pass"),
    ("T-A04", "Unrelated account cannot refund.",
     "Past deadline; outsider calls refundAfterDeadline.",
     "Revert NotClient(outsider). Actual: same.", "Pass"),
    ("T-R01", "Release pays the freelancer once and closes the order.",
     "At deadline - 100 the client calls release.",
     "Released, freelancer +1 ETH, escrow 0, OrderReleased emitted. Actual: same.", "Pass"),
    ("T-R02", "Boundary: release at deadline - 1 succeeds.",
     "setNextBlockTimestamp(deadline - 1); release.",
     "Success, status Released. Actual: success.", "Pass"),
    ("T-R03", "Boundary: release at deadline reverts.",
     "setNextBlockTimestamp(deadline); release.",
     "Revert ReleaseWindowClosed(deadline); state Funded, escrow 1 ETH. Actual: same.", "Pass"),
    ("T-R04", "Release after the deadline reverts.",
     "increaseTo(deadline + 30 days); release.",
     "Revert ReleaseWindowClosed. Actual: same.", "Pass"),
    ("T-F01", "Refund returns the deposit to the client.",
     "increaseTo(deadline + 1); client refunds.",
     "Refunded, client +1 ETH, escrow 0, OrderRefunded emitted. Actual: same.", "Pass"),
    ("T-F02", "Boundary: refund exactly at the deadline succeeds.",
     "setNextBlockTimestamp(deadline); refund.",
     "Success, Refunded. Actual: success.", "Pass"),
    ("T-F03", "Boundary: refund at deadline - 1 reverts.",
     "setNextBlockTimestamp(deadline - 1); refund.",
     "Revert RefundWindowNotOpen(deadline). Actual: same.", "Pass"),
    ("T-S01", "Released is terminal.",
     "Release, then release again and refund before and after the deadline.",
     "Every later call reverts OrderNotFunded; no second payout. Actual: same.", "Pass"),
    ("T-S02", "Refunded is terminal.",
     "Refund, then refund again and release.",
     "Both revert OrderNotFunded. Actual: same.", "Pass"),
    ("T-S03", "Settling one order leaves the other untouched.",
     "Two open orders; release the first.",
     "Second stays Funded; escrow still holds its 1 ETH. Actual: same.", "Pass"),
    ("T-S04", "Accepted limitation: client inaction keeps funds escrowed.",
     "increaseTo(deadline + 365 days) without calling anything.",
     "Order still Funded, escrow still 1 ETH. Actual: same (documented).", "Pass"),
    ("T-E01", "Unknown ids revert.",
     "release/refund on ids 0 and 99; getOrder(42).",
     "Revert UnknownOrder. Actual: same.", "Pass"),
    ("T-E02", "A rejecting payee blocks release without losing funds.",
     "RejectingReceiver as freelancer; release then refund after the deadline.",
     "Revert TransferFailed, order stays Funded, later refund succeeds. Actual: same.", "Pass"),
    ("T-E03", "Reentrant client cannot double-refund.",
     "ReentrantClient funds an order, arms re-entry, calls refund at the deadline.",
     "Revert TransferFailed; Funded; escrow 1 ETH; client contract 0 ETH. Actual: same.", "Pass"),
    ("T-E04", "Plain ETH transfer is rejected.",
     "Send 1 wei to the contract address.",
     "Transaction reverts (no receive/fallback). Actual: reverts.", "Pass"),
    ("T-E05", "Minimum non-zero payment is accepted.",
     "createOrder with 1 wei.",
     "Order stored with amount 1 wei; escrow 1 wei. Actual: same.", "Pass"),
    ("T-E06", "A rejecting client cannot be refunded.",
     "RejectingClient funds an order and calls refund after the deadline.",
     "Revert TransferFailed; order stays Funded; escrow 1 ETH. Actual: same.", "Pass"),
    ("T-E07", "Reentrant freelancer cannot double-release.",
     "ReentrantFreelancer armed with the escrow address and order id; client releases.",
     "Revert TransferFailed; Funded; escrow 1 ETH; freelancer contract 0 ETH. Actual: same.", "Pass"),
    ("T-V01", "Orders are reconstructable from events alone.",
     "Create, release, then query OrderCreated and OrderReleased filters.",
     "One log each with correct fields. Actual: same.", "Pass"),
]

COVERAGE_ROWS = [
    ("contracts/FreelanceFlow.sol", "100%", "100%", "100%", "100%"),
    ("contracts/mocks/*.sol (test-only)", "100%", "50%", "100%", "100%"),
    ("All files", "100%", "94.12%", "100%", "100%"),
]

GAS_ROWS = [
    ("createOrder", "159,415", "49 calls; min 143,721, max 160,821", "Order write, 5 storage slots, one event"),
    ("release", "66,131", "8 calls", "21,000 base + ETH transfer + status write + event"),
    ("refundAfterDeadline", "61,669", "11 calls", "Same shape as release, refund to the client"),
    ("Deployment", "540,488", "0.9% of a 60,000,000 gas block", "Creation bytecode 2,190 B; deployed bytecode 2,153 B"),
]

FINDINGS_HEADER = ["ID / severity", "Finding and impact", "Affected code", "Remediation", "Status / retest"]
FINDINGS_ROWS = [
    ("F-01\nInformational\n(Slither: timestamp)",
     "Block-timestamp comparisons in the three deadline checks. A validator can shift the timestamp by a few seconds, so an order could cross the boundary marginally earlier or later.",
     "contracts/FreelanceFlow.sol L141, L168, L190",
     "No code change. The deadline is the business rule itself; the windows are disjoint, and drift of seconds cannot redirect funds, bypass authorisation or enable a second payout.",
     "Accepted and documented. Boundary tests T-R02, T-R03, T-F02, T-F03 re-run: 31/31 pass."),
    ("F-02\nInformational\n(Slither: low-level-calls)",
     "Low-level call{value:} in release. If the return value were ignored, a failed payout would be recorded as a successful release.",
     "contracts/FreelanceFlow.sol L174",
     "Return value checked immediately; failure reverts the whole transaction and restores status and balance. Low-level call is required to pay contract payees (transfer/send only forward 2,300 gas).",
     "Accepted with control. Re-verified by T-E02 and T-E07 (rejecting and reentrant payees): 31/31 pass."),
    ("F-03\nInformational\n(Slither: low-level-calls)",
     "Same pattern in refundAfterDeadline for the client side.",
     "contracts/FreelanceFlow.sol L196",
     "Same return-value check; failure reverts and the order stays Funded, so the deposit is never silently lost.",
     "Accepted with control. Re-verified by T-E03 and T-E06: 31/31 pass."),
    ("F-04\nLow (manual)",
     "Forced ETH: address(this).balance can exceed the sum of open orders if ETH is force-sent (selfdestruct or block beneficiary). There is no sweep function, so the surplus is unrecoverable.",
     "Whole contract (no receive, no sweep, no owner)",
     "Documented as a residual risk. A sweep would require an administrator, which contradicts the no-custodian design; the practical impact is bounded to accidentally force-sent dust.",
     "Accepted and documented (§1.4, §6.3). No test can repay the sender because the sender is unknown."),
    ("F-05\nLow (manual)",
     "Unilateral client control: the client decides whether to release and can always refund after the deadline, so the freelancer carries delivery risk. Conversely, a passive client leaves funds escrowed.",
     "release, refundAfterDeadline (design)",
     "Inherent to the confirmed scope: client confirmation is the release signal and there is no arbiter. Mitigated by documentation and by advising a deadline margin.",
     "Accepted. T-S04 demonstrates the locked state; §1.4 and §7.2 state the trade-off and the future fix."),
    ("F-06\nProcess\n(resolved)",
     "Build artifacts were stale relative to the source on disk. Slither refused to map source locations (InvalidCompilation: source map outside the cached source), which would also have broken any attempt to verify a deployment made from those artifacts.",
     "artifacts/, cache/",
     "npx hardhat clean && npx hardhat compile; artifacts regenerated from the submitted source before analysis and before packaging.",
     "Fixed. Recompile succeeded (6 sources, evm target paris); 31/31 tests pass; Slither then completed on the refreshed artifacts."),
]

MANUAL_SECTIONS = [
    ("Access control.",
     "Every state-changing settlement function compares msg.sender with order.client before touching state, and the comparison is per order rather than global. There is no owner, no DEFAULT_ADMIN_ROLE and no pauser, so a compromise of one account cannot affect other orders. The cost of this choice is the absence of an emergency brake and of an arbiter; both are recorded as deliberate exclusions rather than omissions."),
    ("Checks-effects-interactions and reentrancy.",
     "Both payout paths write the terminal status before the external call, so even without the guard a nested call would find the order no longer Funded. ReentrancyGuard adds a second, independent barrier. The reentrancy tests use hostile contracts on both sides: a client re-entering refundAfterDeadline (T-E03) and a freelancer re-entering release (T-E07). In both cases the nested call reverts, the low-level call returns false and the outer transaction reverts with TransferFailed, leaving state and balances unchanged. CEI plus the guard is therefore validated by behaviour, not just by inspection."),
    ("Input validation.",
     "createOrder rejects the zero address, a payee equal to the payer, zero value and a deadline that is not strictly in the future. Each rule has a negative test (T-C03 to T-C07) and each revert carries the offending value where useful, which makes failures diagnosable on-chain."),
    ("Repeated execution.",
     "Repetition is blocked structurally rather than by a counter: Released and Refunded are terminal, and both payout functions require Funded. T-S01 and T-S02 attempt a second settlement both before and after the deadline, and T-S03 confirms that settling one order cannot spend the deposit of another."),
    ("Ether handling.",
     "Apart from forced ETH, the contract holds ETH only against open orders: there is no receive or fallback, so a plain transfer reverts (T-E04). Both payouts use call{value:} with the return value checked, so a rejecting recipient cannot burn the deposit — the order simply stays Funded and remains refundable (T-E02, T-E06). Forced ETH is possible and is treated as a bounded gap rather than a defect (F-04): ETH force-sent by selfdestruct or a block beneficiary can push the total balance above the sum of open orders, the surplus belongs to no order and cannot be attributed or extracted, and no sweep function exists because a sweep would require an administrator — precisely the single point of control this design removes. The effects are confined to the total balance: every order still settles exactly the amount recorded for it, and §1.4 states the same limitation."),
    ("State transitions and timestamps.",
     "The release window (t < deadline) and the refund window (t >= deadline) are disjoint and cover the whole timeline, so exactly one transition is available at any moment and neither can be replayed. Timestamp dependence is limited to this boundary; a validator's few seconds of drift can change when the boundary is crossed but never who may act or where the funds go (F-01)."),
    ("Denial of service.",
     "There is no loop over an unbounded array, no push payment and no external dependency, so one order cannot block another and a failing recipient only fails its own transaction. Order ids are sequential, which caps the design at low-to-moderate volume; a marketplace would need indexed ids or per-user enumerations."),
    ("On-chain privacy.",
     "Only the two addresses, the amount, the deadline, the status and an opaque 32-byte hash are stored. Anything an observer could correlate with a person must stay off-chain; the reference hash is documented as a commitment to a document, not as a place to hide low-entropy secrets, because a hash of a guessable value is itself reversible by brute force."),
    ("Integer arithmetic and dependencies.",
     "Arithmetic is checked by solc 0.8.24; there is no unchecked block, no cast and no manual overflow handling to review. The only third-party code in the artifact is OpenZeppelin ReentrancyGuard 5.0.2, pinned exactly in package.json and covered by its own upstream audits; the risk is therefore version drift, which the lockfile prevents."),
    ("Emergency controls and upgradeability.",
     "Neither is implemented. An upgrade path or a pause switch would reintroduce exactly the central authority the design removes, and would move the trust question from code to whoever holds the key. The trade-off is accepted explicitly: bugs cannot be patched, and a defect would have to be handled by deploying a new contract and migrating users, which is stated in §7.2 as future work rather than presented as a current capability."),
]

REFERENCES = [
    "[1] OpenZeppelin, “OpenZeppelin Contracts 5.0.2 — ReentrancyGuard,” 2024. https://docs.openzeppelin.com/contracts/5.x/api/utils#ReentrancyGuard (accessed 29 November 2026).",
    "[2] Solidity Team, “Solidity 0.8.24 Documentation,” 2024. https://docs.soliditylang.org/en/v0.8.24/ (accessed 29 November 2026).",
    "[3] Solidity Team, “Reserved Keywords,” Solidity 0.8.24 Documentation. https://docs.soliditylang.org/en/v0.8.24/cheatsheet.html#reserved-keywords (accessed 29 November 2026).",
    "[4] Nomic Foundation, “Hardhat 2 Documentation,” 2026. https://hardhat.org/docs (accessed 29 November 2026).",
    "[5] Trail of Bits, “Slither 0.11.6 — Detector Documentation,” 2026. https://github.com/crytic/slither/wiki/Detector-Documentation (accessed 29 November 2026).",
    "[6] Smart Contract Weakness Classification Registry, “SWC-107 Reentrancy” and “SWC-116 Block values as a proxy for time,” 2024. https://swcregistry.io/ (accessed 29 November 2026).",
    "[7] Etherscan, “Sepolia Testnet Explorer,” 2026. https://sepolia.etherscan.io/ (accessed 29 November 2026).",
    "[8] Ethereum Foundation, “Sepolia Testnet,” 2026. https://ethereum.org/en/developers/docs/networks/ (accessed 29 November 2026).",
]

CONTENT = {}

CONTENT["Abstract"] = [
    ("p", "FreelanceFlow is a Solidity 0.8.24 smart-contract escrow for one-off digital freelance engagements. A client funds a single order in native ETH, naming the freelancer, a deadline and a 32-byte hash of an off-chain statement of work. Before the deadline only the client can release the deposit; at or after it only the client can refund it. The contract has no owner, administrator, pause or upgrade role: authorisation is evaluated per order, so no third party can move funds and the deployer has no privilege afterwards. On-chain state is limited to the two parties, the amount, the deadline, the status and an opaque hash, and three events let an outside observer rebuild an order from logs alone. The order status is a three-value enum whose two terminal states reject any further settlement, so at most one payout per order is possible, and checks-effects-interactions ordering plus OpenZeppelin ReentrancyGuard protect both payout paths. The contract is deployed on Ethereum Sepolia at [[CONTRACT_ADDRESS]] and verified on Etherscan. A Hardhat and Mocha suite of 31 tests covers positive, negative, boundary, authorisation, repetition, Ether-handling and event behaviour and reaches 100% statement, branch, function and line coverage of the contract. Slither 0.11.6 reported five informational results — timestamp comparisons and two low-level value calls — all of which were adjudicated in the security review, while two residual risks (forced ETH and unilateral client control) are documented rather than hidden."),
]

CONTENT["1.1 Project Title"] = [
    ("p", "The final title is FreelanceFlow: A Smart Contract Escrow for Digital Freelance Services. It names the mechanism (an escrow), the medium (a smart contract) and the market (digital freelance services), and it stayed unchanged from the proposal because the scope did not move."),
    ("p", "Two details changed between the proposal and the implementation, both of them technical rather than conceptual. First, the order field that the proposal called reference is named referenceHash in the contract, because reference is a reserved keyword in Solidity 0.8.24; the meaning is identical — an opaque commitment to an off-chain statement of work. Second, the lifecycle was written down as Funded -> Released or Funded -> Refunded with both targets terminal, which is what the tests now assert rather than merely describe."),
    ("p", "The project deliberately stays at the size of a cheque rather than a marketplace. The judgement behind that choice is the one the course guideline makes explicit: a small contract with strong authorisation, valid state transitions, complete tests, a documented review and a verified deployment demonstrates more understanding than a large system with unfinished corners."),
]

CONTENT["1.2 Objectives"] = [
    ("p", "The four objectives below were fixed in the proposal and are restated here as acceptance criteria, so that each can be checked against evidence rather than asserted. The Status column points to the test identifiers, report sections or appendices that discharge it."),
    ("table", ["ID", "Objective", "Success criterion", "Status / evidence"], OBJECTIVE_ROWS, [1.0, 4.2, 7.4, 4.0], 8.4),
    ("p", "Objective O4 is the one that spans the whole development cycle: it is satisfied only when a public deployment exists, its metadata is recorded, the source is verified and the security review has been written up with retesting evidence. Sections 4 to 6 and Appendices D and E are the evidence trail for it, and the deployment record is reproduced verbatim from deployment/deployment-information.txt so that the report and the repository cannot drift apart."),
    ("p", "Success was not defined as “the contract compiles”. It was defined as behaviour that can be observed: reverts with named errors on the negative paths, unchanged balances after failed settlement, terminal states that refuse a second payout, and event logs from which a third party can reconstruct an order without reading storage."),
]

CONTENT["1.3 Background and Motivation"] = [
    ("p", "Two parties who have never worked together must exchange money for work that is delivered later and judged qualitatively. The client's risk is paying for work that never arrives or does not meet the brief; the freelancer's risk is delivering and then chasing payment. Neither party can verify the other's intent, and the amount is usually too small for litigation to be rational, so the dispute is normally settled by whoever holds the money."),
    ("p", "Existing approaches resolve this by inserting a custodian. Freelance platforms hold the funds in their own accounts, apply their own release rules and reserve the right to freeze a balance or reverse a decision; their records, not the parties', are the authority in a dispute. Card and wallet-based escrow services add fees and settlement delays and bring their own jurisdictional and chargeback rules. In both cases the mechanism that makes the trade safe also creates a single point of control: the operator can decide when funds move, can change the rules mid-transaction, and can be wrong, insolvent or simply slow."),
    ("p", "FreelanceFlow replaces the operator with code. The client deposits ETH when the order is created, the contract holds it, and the only two exits are fixed at deployment: release to the freelancer before the deadline, or refund to the client at and after it. Neither exit is automatic and neither can be taken by anyone other than the client, so the contract behaves like a cheque with a date rather than like a platform."),
    ("bullets", [
        "Neutral custody: the deposit sits in a contract whose rules both parties could read before funding, not in an account controlled by one of them.",
        "Fixed rules: parameters cannot be revised while money is at stake, because there is no administrator to revise them.",
        "Auditable settlement: three events record every state change, so a third party can rebuild an order and its history from public chain data.",
        "No off-chain dependency: the contract has no oracle and no backend, so it cannot be disabled by a service going down.",
    ]),
    ("p", "Why blockchain rather than a database is the honest question, and the answer is the write authority rather than the storage. A database can hold the same fields, but the party that operates it decides what the record says, including retroactively. Here the record is written by the two parties' own signed transactions and cannot be rewritten by either of them, so verifiability does not depend on trusting a third party. The price of that property is paid in gas, public state and irreversibility — which is why the scope was cut to what is actually checkable on-chain."),
    ("p", "The stakeholders are therefore: a client who wants proof that the money only moves when it says so; a freelancer who wants a settlement path that does not depend on the client's goodwill or a platform's queue; and a third party — an accountant, an arbitrator in a later dispute, or simply the counterparty's auditor — who wants to verify a payment without asking either party for a statement."),
]

CONTENT["1.4 Scope and Limitations"] = [
    ("p", "Implemented scope. The deliverable is one contract with one order type, and it does the following:"),
    ("bullets", [
        "createOrder: a payable function that escrows native ETH against a named freelancer, a deadline and a bytes32 reference hash, and returns a sequential order id.",
        "release: client-only, before the deadline, paying the escrowed amount to the freelancer exactly once.",
        "refundAfterDeadline: client-only, at or after the deadline, returning the escrowed amount to the client exactly once.",
        "getOrder: a view returning the full order record; unknown ids revert with UnknownOrder.",
        "Per-order authorisation with no owner, administrator, pause or upgrade role; the deployer is an ordinary account after deployment.",
        "Three events (OrderCreated, OrderReleased, OrderRefunded) and ten custom errors for diagnosable failures.",
    ]),
    ("p", "Excluded by design. Arbitration and dispute resolution; a freelancer claim or timeout path; partial payments, milestones and staged release; fees, interest and cancellation; ERC-20 or ERC-721 assets; reputation, ratings and messaging; any production user interface beyond Remix, Etherscan and the interaction script; and any use of real funds. A bilateral exit and an optional arbiter are the first items of future work (§7.2)."),
    ("p", "Assumptions. Both parties agree the deadline off-chain before funding and treat client confirmation as the release signal; the freelancer controls an address that can accept ETH; and the reference hash is derived from a document both parties hold. Each of these is an assumption, not a guarantee the contract can enforce."),
    ("p", "Known constraints and limitations, all of which are visible in behaviour rather than hidden in prose:"),
    ("bullets", [
        "Unilateral settlement: the client decides whether to release, and can always refund after the deadline, so the freelancer carries delivery risk; conversely a passive client leaves the deposit escrowed indefinitely because refunds are never automatic (T-S04).",
        "No arbitration: the contract cannot judge whether the work was delivered, so a disputed order simply waits for one party to act.",
        "Forced ETH: ETH force-sent by selfdestruct or a block beneficiary cannot be attributed to any order and cannot be swept, because sweeping would require an administrator (F-04).",
        "Deadline granularity: one block timestamp, roughly twelve seconds on Sepolia, so parties should leave a margin around the deadline.",
        "Sequential ids and a single order type: suitable for low-to-moderate volume, not for a high-throughput marketplace.",
        "Public permanence: everything stored is visible forever and cannot be deleted, so no personal or confidential data may be written, hashed or otherwise.",
        "Test network only: Sepolia ETH has no value, and the contract has not been audited for mainnet economics.",
    ]),
]

CONTENT["2.1 Architecture Overview"] = [
    ("p", "The system has three layers and no backend. The actor layer is a pair of externally owned accounts signing with MetaMask; the contract layer is the single FreelanceFlow deployment on Sepolia, which is the only source of truth; and the tooling layer is Hardhat — deployment and interaction scripts, the test suite, and Etherscan for verification. Nothing between the wallet and the contract interprets a request, so there is no service that can deny one."),
    ("img", FIG1, 16.4, "Figure 1: Architecture of FreelanceFlow. Numbered arrows mark the six interactions described in the text; the contract accounts for each order separately; forced ETH may increase the total balance beyond the amount held for open orders."),
    ("p", "Flow 1 is the client funding an order: createOrder{value} stores the record with status Funded and the escrowed amount, and emits OrderCreated. Flow 4 is the same transaction's other half, the bytes32 commitment to an off-chain statement of work, which is the only thing that crosses from the document world into the chain. Flows 2 and the refund path are the two exits, both client-only and mutually exclusive in time; flow 2 additionally shows that the contract, not the client, pays the payee, which is what removes the counterparty risk on either side. Flow 3 is read-only: any observer can call getOrder or replay events. Flows 5 and 6 are development-time only and never appear in the runtime path."),
    ("p", "The separation is deliberate. Keeping the contract free of oracles, upgrade proxies and external calls (other than the value transfer itself) means the deployed bytecode has no dependency that could fail, be paused, or be replaced, and the 2,153 bytes of deployed bytecode can be read in full by a reviewer. The cost is that anything requiring judgement — whether work was delivered — is outside the system entirely, which is why the release is a client action rather than an automatic condition."),
    ("p", "Data design follows the same principle: the chain stores the minimum needed to settle and to audit, and the document, the conversation and the deliverables stay off-chain. The reference hash is the only bridge, and it is a commitment rather than a pointer, so no one needs a gateway or a pinning service to use the contract."),
]

CONTENT["2.2 User Roles and Access Control"] = [
    ("p", "There are three participating roles and one deliberately absent one. Authorisation is not a global role table but a per-order comparison: a caller is allowed to settle an order if and only if it is the client recorded in that order, which means rights cannot leak across orders and a new order cannot inherit an old privilege."),
    ("table", ["Role", "Rights", "Enforcement", "Evidence"], ROLE_ROWS, [3.0, 6.6, 4.6, 2.4], 8.4),
    ("p", "The choice not to inherit Ownable or AccessControl is the central design decision of this project and deserves to be stated plainly. A conventional escrow contract gives an owner the ability to pause, arbitrate or upgrade. Each of those powers is also a power to withhold a payout or to redirect it, and the owner becomes exactly the trusted third party the system was built to remove. Without an owner the contract cannot be paused or patched, but it also cannot be abused by whoever deployed it — the deployer's only unique action is the deployment transaction itself."),
    ("p", "The freelancer is a passive payee by design. It does not need to sign anything to receive money, which avoids the common failure where a freelancer's key is unavailable at settlement time; the corollary is that the freelancer cannot force a settlement and must rely on the client acting or on the deadline passing. Third parties have read-only access, which is what makes the audit story work: an observer can verify an order without either party's cooperation."),
]

CONTENT["2.3 Data and Process Design"] = [
    ("p", "Storage is one counter, one mapping and one struct. The counter doubles as the id sequence, and existence is detected through the client address rather than through the status enum — an important detail, because Funded is the enum's zero value and would otherwise make an uninitialised slot indistinguishable from a real order."),
    ("table", ["Element", "Type", "Purpose", "Notes"], STORAGE_ROWS, [3.1, 4.0, 5.4, 4.1], 8.4),
    ("p", "The struct occupies five storage slots: two for the addresses, one each for amount, deadline and reference hash, with the one-byte status packed beside the freelancer address. That is 160 bytes per order plus the cost of the mapping slot, which is a useful sanity check on the gas numbers reported in §5.3."),
    ("p", "The lifecycle is a three-state machine with two terminal states, and the two exits are separated by time rather than by a flag:"),
    ("img", FIG2, 16.4, "Figure 2: Order lifecycle. Entry requires a strictly future deadline; the release and refund windows are disjoint, and both targets are terminal."),
    ("p", "A complete order therefore proceeds as follows:"),
    ("numbers", [
        "The client and freelancer agree terms off-chain and produce a statement of work; the client computes its keccak256 hash.",
        "The client calls createOrder{value: amount}(freelancer, deadline, referenceHash); the contract stores the order as Funded and emits OrderCreated with the order id.",
        "Either before the client is satisfied (any time before the deadline) or after it has given up waiting, one of two calls is made — and only the client may make it: release before the deadline, refundAfterDeadline at or after it.",
        "The chosen call writes the terminal status, transfers the escrowed amount to the corresponding party, and emits OrderReleased or OrderRefunded; the other call is now permanently unavailable.",
        "Any third party replays OrderCreated with OrderReleased or OrderRefunded for the same id and obtains the whole history of the order without consulting either party.",
    ]),
    ("p", "Events carry the fields needed to reconstruct an order, so the audit path never depends on reading private storage:"),
    ("table", ["Event", "Fields", "Emitted by", "What it proves"], EVENT_ROWS, [3.0, 6.4, 2.9, 4.3], 8.4),
]

CONTENT["2.4 Technology Stack"] = [
    ("p", "The stack is intentionally small: one compiler version, one framework, one library inside the contract, one test network and one verification service. Every version below is pinned in package.json and in the lockfile, so a rebuild reproduces the same bytecode hash."),
    ("table", ["Technology", "Version", "Role", "Rationale"], STACK_ROWS, [4.2, 2.6, 3.8, 6.0], 8.4),
    ("p", "Two settings matter more than the rest. The EVM version is paris rather than the compiler default, because cancun targets emit PUSH0 and would pin the contract to newer chains than some test tooling supports; paris keeps the bytecode portable and is recorded so that verification matches. The optimizer runs at 200, the usual compromise between deployment and runtime cost, and that number is part of the verification settings rather than a local preference."),
    ("p", "OpenZeppelin appears once, as ReentrancyGuard. Ownable and Pausable were considered and rejected for the reason given in §2.2, and ERC-20/ERC-721 were never needed because the escrow is native ETH. Being able to say why a library is absent, not only why it is present, is part of using one responsibly."),
]

CONTENT["3.1 Contract Functionality"] = [
    ("p", "The contract has three state-changing functions, one view and nothing else. createOrder is the only entry point that brings value in; release and refundAfterDeadline are the only two that take value out; getOrder reads. That asymmetry — one door in, two mutually exclusive doors out — is what makes the invariants short enough to check by reading."),
    ("p", "createOrder validates four things before it writes anything: the freelancer is not the zero address, the freelancer is not the client, the payment is non-zero, and the deadline is strictly in the future. It then assigns the next id, stores the record with status Funded, and emits OrderCreated including the id, both parties, the amount, the deadline and the reference hash. Nothing is stored that the parties did not supply, and no amount is derived from state, so each order settles exactly the amount recorded for it. In normal operation the balance consists of order funds; forced ETH can make the total exceed the sum of open orders, but every order still settles exactly the amount recorded for it."),
    ("p", "release requires three conditions that are true together: the caller is the order's client, the order is still Funded, and the current block timestamp is strictly before the deadline. It writes Released, reads the amount and payee into local variables, transfers the value with a checked low-level call and emits OrderReleased. refundAfterDeadline mirrors it with the opposite time condition and refunds to the client. Both are nonReentrant, and both leave the order record intact rather than deleting it, so the audit trail survives settlement."),
    ("p", "The obligation the contract does not attempt is judging the work. Delivery quality, scope creep and partial completion are off-chain facts; the contract only records that a client decided to pay or that time ran out. This is a limitation of the model, stated in §1.4, not an implementation gap."),
    ("p", "Every externally reachable item is documented with NatSpec, including its access rule, its state effect and the errors it can raise, which is also what makes the interface table in §3.2 derivable from the source rather than from memory."),
]

CONTENT["3.2 Interface Description"] = [
    ("p", "The table lists every item in the public interface — functions, the struct and enum they operate on, events, the inherited modifier and the custom errors — with the access rule and the failure modes. Revert conditions are named errors rather than string messages, which is why they can be asserted exactly in the tests."),
]

TRAILING = {}
TRAILING["interface"] = [
    ("p", "Two conventions are worth pointing out. Indexed event fields are chosen so that the useful filters are cheap: orderId is always indexed, so a filter by order is a single topic match, and the party that received the funds is indexed on each settlement event, so a payee's history is also one filter. And the errors carry arguments — NotClient(caller), UnknownOrder(id), ReleaseWindowClosed(deadline) — so a failed transaction is diagnosable from the revert data alone, without a block explorer decoding strings."),
]

CONTENT["3.3 Important Implementation Decisions"] = [
    ("h3", "Checks-effects-interactions and a guard, together"),
    ("p", "The two protections are not redundant in a way that allows dropping one. Writing the terminal status before the transfer is what makes the state machine correct even if the guard were removed; the guard is what keeps a hostile recipient from re-entering while the outer call is still unwinding. T-E03 and T-E07 exercise exactly this combination with hostile contracts on the client and payee sides, and the observed outcome — nested call reverts, outer call reverts, state and balances untouched — is the behaviour both mechanisms were chosen for."),
    ("h3", "call{value:} rather than transfer or send"),
    ("p", "transfer and send forward only 2,300 gas, which breaks for payees that are contracts with any logic in their receive function, and a failed send is easy to ignore. call forwards full gas and returns a boolean that the code checks explicitly; on failure the whole transaction reverts, which restores both status and balance. The trade-off is that call hands control to the recipient, which is precisely why the guard and CEI ordering are in place. Slither flags the two call sites as informational (F-02, F-03); the flag is the correct reminder to check the return value, which the code does."),
    ("h3", "Terminal enum states with an address-based existence check"),
    ("p", "Funded is the enum's zero value, so an order that was never written and an order that is open would both read as Funded if existence were tested through the status. Existence is therefore tested through order.client != address(0) inside _getOrder, and every read path goes through it. This is a one-line decision that removes a class of bug where an unknown id silently behaves like an open order."),
    ("h3", "No receive, no fallback, and the forced-ETH caveat"),
    ("p", "Rejecting plain transfers means that, barring forced ETH, the balance grows only through createOrder, so a stray deposit cannot be mistaken for an order's collateral. The exception is ETH pushed by selfdestruct or a block beneficiary, which no contract can refuse; that surplus sits in the balance without belonging to any order — it is unattributable, cannot be extracted, and does not change what any order settles — and is documented as residual risk F-04 rather than papered over with a sweep function and a privileged role."),
    ("h3", "Per-order authorisation instead of an owner"),
    ("p", "Settlement rights are evaluated against the order record, not against a contract-wide role. The consequences are all intentional: no administrator can freeze or redirect a payout; the deployer gains nothing after deployment; the cost is the absence of arbitration and emergency stops, which §7.2 proposes to add only in a form that keeps a neutral third party accountable."),
    ("h3", "bytes32 referenceHash instead of a string"),
    ("p", "A fixed 32-byte commitment costs one word of storage and reveals nothing about the document, whereas a string would cost per byte and publish whatever was put in it. Hashing also enforces the privacy rule mechanically: a party cannot accidentally upload an address or a name into a field designed for a hash. The field is named referenceHash because reference is reserved in Solidity 0.8.24."),
    ("h3", "Disjoint time windows"),
    ("p", "The release window is t < deadline and the refund window is t >= deadline, which partition the timeline with no overlap and no gap. Exactly one exit is available at any instant, so a caller cannot choose between two valid paths and a miner cannot reorder a release into a refund or the reverse."),
]

CONTENT["3.4 Representative Code Excerpts"] = [
    ("p", "Three excerpts carry most of the reasoning; the complete source is reproduced in Appendix A and in contracts/FreelanceFlow.sol."),
    ("p", "Validation and creation (lines 133–154). The four checks all run before the first write, so a failed creation costs no storage and leaves no partial record:"),
    ("code", [
        "function createOrder(",
        "    address freelancer,",
        "    uint256 deadline,",
        "    bytes32 referenceHash",
        ") external payable returns (uint256 orderId) {",
        "    if (freelancer == address(0)) revert ZeroAddress();",
        "    if (freelancer == msg.sender) revert IdenticalParties();",
        "    if (msg.value == 0) revert ZeroValue();",
        "    if (deadline <= block.timestamp) revert DeadlineNotInFuture();",
        "",
        "    orderId = ++orderCount;",
        "    _orders[orderId] = Order({",
        "        client: msg.sender, freelancer: freelancer, amount: msg.value,",
        "        deadline: deadline, referenceHash: referenceHash, status: Status.Funded",
        "    });",
        "",
        "    emit OrderCreated(orderId, msg.sender, freelancer, msg.value, deadline, referenceHash);",
        "}",
    ]),
    ("p", "Release (lines 164–178). The access rule, the state guard and the time window are checked in that order, then the terminal status is written before the money moves; the return value of the call decides whether the whole transaction survives:"),
    ("code", [
        "function release(uint256 orderId) external nonReentrant {",
        "    Order storage order = _getOrder(orderId);",
        "    if (msg.sender != order.client) revert NotClient(msg.sender);",
        "    if (order.status != Status.Funded) revert OrderNotFunded(orderId);",
        "    if (block.timestamp >= order.deadline) revert ReleaseWindowClosed(order.deadline);",
        "",
        "    order.status = Status.Released;",
        "    uint256 amount = order.amount;",
        "    address freelancer = order.freelancer;",
        "",
        "    (bool success, ) = payable(freelancer).call{value: amount}(\"\");",
        "    if (!success) revert TransferFailed(freelancer, amount);",
        "",
        "    emit OrderReleased(orderId, freelancer, amount);",
        "}",
    ]),
    ("p", "Existence (lines 220–223). One private helper is the single gate for every read and write, which is why an unknown id cannot behave like an open order:"),
    ("code", [
        "function _getOrder(uint256 orderId) private view returns (Order storage order) {",
        "    order = _orders[orderId];",
        "    if (order.client == address(0)) revert UnknownOrder(orderId);",
        "}",
    ]),
]

CONTENT["4.1 Deployment Configuration"] = [
    ("p", "Every setting below is part of the deployment record and is also fixed in hardhat.config.js, so the verification step does not need flags and cannot silently diverge from the deployment. The settings were chosen before the first deployment and never changed afterwards."),
]
TRAILING["config"] = [
    ("p", "The deployment tool is a script rather than the Remix UI, for one reason: the script can write the metadata down. scripts/deploy.js reads the compiler and optimizer settings back out of the build-info file, records the block timestamp and the Etherscan URL, and writes both a machine-readable JSON and the human-readable deployment-information.txt required by the submission checklist. A manual deployment would leave those fields to memory."),
]

CONTENT["4.2 Deployment Information"] = [
    ("p", "One contract, no constructor arguments, so one row is the whole record. The values are copied from deployment/deployment-information.txt, which the deployment script writes; the same values appear in the README so that the repository and the report agree."),
]
TRAILING["deployinfo"] = [
    ("note", "The values above are copied from deployment/deployment-information.txt; scripts/fill-report-placeholders.ps1 reads the same JSON record and writes them into this table, so the report cannot disagree with the deployment record."),
    ("p", "The deployer address is recorded as well, because it is the only account with any distinctive role in the deployment, and it is a dedicated test wallet: no key with real value was ever used, and the private key exists only in the git-ignored .env file. The block number and transaction hash are recorded so that the deployment itself is checkable independently of the address."),
]

CONTENT["4.3 Etherscan Verification"] = [
    ("p", "Verification was performed with the Hardhat plugin, which submits the standard-JSON input and the constructor arguments to Etherscan:"),
    ("code", ["npx hardhat verify --network sepolia [[CONTRACT_ADDRESS]]"]),
    ("p", "No constructor arguments are passed because the contract takes none. The three settings that must match the deployment are the compiler version 0.8.24, the optimizer (enabled, 200 runs) and the EVM version paris; all three come from hardhat.config.js, so the verification command inherits them instead of restating them."),
    ("p", "The evidence to look for on the resulting page is an exact-match verification badge, the compiler and optimizer settings echoing the table in §4.1, and a reconstructed source file identical to contracts/FreelanceFlow.sol. A “similar match” would mean the settings disagreed, which is the usual cause of a failed verification: one changed optimizer run count is enough to change the bytecode metadata."),
    ("p", "What verification establishes is narrower than “the code is correct” and wider than “the code compiles”: it establishes that the bytecode at that address was produced from this source with these settings. That is what lets a reader of this report audit the deployed artefact rather than a repository that may have moved on, and it is the reason the submission checklist pairs the address with the source file."),
    ("note", "Screenshot evidence: the verified contract page (with the exact-match badge and the settings panel) is captured as screenshots/verification.png; the deployment transaction page as screenshots/deployment.png; the test run as screenshots/testing.png."),
]

CONTENT["5.1 Testing Environment"] = [
    ("p", "Tests run against the in-process Hardhat Network rather than a public testnet: state can be reset between tests, block timestamps can be moved to an exact second, and a failing assertion reports a stack trace instead of a transaction hash. The same bytecode is produced by the same compiler settings, so the behaviour under test is the behaviour that gets deployed."),
    ("table", ["Item", "Value"], TEST_ENV_ROWS, [4.2, 12.4], 8.6),
    ("p", "The four mocks exist to make negative behaviour observable rather than hypothetical: RejectingReceiver and RejectingClient refuse ETH, and ReentrantClient and ReentrantFreelancer attempt to re-enter during a payout. They are deployed only in tests and are excluded from the audit scope, since they are harness code rather than product code."),
]

CONTENT["5.2 Test-Case Summary"] = [
    ("p", "Thirty-one tests cover the categories the guideline requires. Identifiers are stable and are referenced from the security findings, so a reader can move from a claim in Chapter 6 to the test that supports it. Every test states its precondition explicitly, because most escrow bugs live in the state a test starts from rather than in the call it makes."),
]
TRAILING["tests"] = [
    ("p", "Coverage of the contract itself is complete; the repository-wide branch figure is lower only because two mocks contain deliberately unreachable branches used to arm re-entrancy:"),
    ("table", ["File", "Statements", "Branches", "Functions", "Lines"], COVERAGE_ROWS, [6.0, 2.6, 2.6, 2.6, 2.6], 8.4),
]

CONTENT["5.3 Test Evidence"] = [
    ("p", "The raw evidence lives beside the code so that it can be regenerated rather than trusted: test/test-output.txt holds the complete run of npm test followed by npm run coverage, test/gas-report.txt holds the gas table produced with REPORT_GAS=true, and coverage/lcov-report/index.html holds the per-line report."),
    ("table", ["Operation", "Gas (avg)", "Sample", "What it covers"], GAS_ROWS, [3.4, 2.2, 5.0, 5.6], 8.4),
    ("p", "Three specific pieces of evidence are worth naming, because each answers a different doubt. T-R03 and T-F02 sit one second apart around the same deadline and produce opposite outcomes — a revert and a success — which is the only convincing demonstration that the two windows are disjoint rather than merely described as such. T-E02 shows a payout failing without losing the deposit: the rejecting payee causes a revert, the order stays Funded, and the refund after the deadline still succeeds, which proves that, once the failed transfer is rolled back, the order status and that order's funds are exactly as recorded. T-E03 shows a hostile recipient attempting to re-enter and failing, with the contract's balance and the attacker's balance both measured afterwards."),
    ("p", "The gas figures also serve as a plausibility check on the design: deployment at 540,488 gas is 0.9% of a block, and each settlement is roughly 62,000–66,000 gas, so a two-party escrow is affordable without any layer-two assumptions. A larger design — storage of strings, arrays of milestones, or an on-chain dispute state machine — would have shown up here first."),
]

CONTENT["6.1 Audit Scope and Methodology"] = [
    ("p", "Scope. In scope: contracts/FreelanceFlow.sol, the only deployed contract. Out of scope: contracts/mocks/* (test harness, never deployed) and @openzeppelin/contracts/utils/ReentrancyGuard.sol (audited upstream and pinned at 5.0.2). The review combined a tool-based pass with a manual pass, and every tool result was adjudicated rather than pasted."),
    ("bullets", [
        "Tool: Slither 0.11.6, run on 29 November 2026 against solc 0.8.24 with the deployment settings, 102 detectors enabled.",
        "Command: slither . --compile-force-framework hardhat --hardhat-ignore-compile --filter-paths \"contracts/mocks|node_modules\".",
        "Output: 5 results across 9 analysed contracts — three timestamp-comparison instances and two low-level value calls; archived verbatim in audit/slither-report.txt and audit/slither-report.json.",
        "Manual pass: access control, CEI and reentrancy, input validation, repeated execution, Ether handling, state transitions, DoS surface, timestamp limitations, on-chain privacy, integer arithmetic, dependencies, emergency controls.",
        "Retest rule: each finding was either fixed and retested or accepted with a written justification; in both cases the full suite was re-run against the final source.",
    ]),
    ("p", "A process finding came out of the analysis itself. Slither refused to map source locations because the cached build no longer matched the source on disk (artifacts were stale after a late edit). The build was regenerated with npx hardhat clean and npx hardhat compile before the analysis was accepted, and the same step was repeated before packaging, because stale artifacts would also break Etherscan verification. It is recorded as F-06 rather than quietly fixed: a report that hides the moment its own evidence was inconsistent is less useful than one that shows the check."),
]

CONTENT["6.2 Findings Summary"] = [
    ("p", "The table records every finding, including the two that are design limitations rather than defects. Severity follows the usual scale; the classification in brackets names the detector for tool results and manual for review results."),
]
TRAILING["findings"] = [
    ("p", "Interpretation. No high or medium severity issue was found, and none of the five tool results corresponds to an exploitable path: the timestamp comparisons implement the business rule and cannot redirect funds, and both low-level calls check their return value and revert on failure. The two most consequential observations are therefore the manual ones. F-04 (forced ETH) is a real but bounded residual: the surplus is unattributable and unrecoverable, and fixing it would require the administrator the design removes. F-05 (unilateral client control) is the honest cost of choosing the client as the release signal; it is a property of the trust model, and the mitigation is disclosure and a deadline margin, not code."),
    ("p", "What the review did not find is worth stating too: no reentrancy path survived the guard and CEI ordering, no arithmetic issue exists under 0.8.24, no authorisation gap was found on either payout path, and no denial-of-service vector exists because there is no loop or push payment. Those absences are supported by the tests referenced in each row rather than asserted."),
]

CONTENT["6.3 Manual Security Review"] = []
for lead, body in MANUAL_SECTIONS:
    CONTENT["6.3 Manual Security Review"].append(("p", lead + "||" + body))
CONTENT["6.3 Manual Security Review"].append(("p", "Overall, the contract is small enough that the review can be exhaustive rather than sampled, and the residual risks are the ones a reviewer would expect from the chosen model: no arbiter, no emergency stop, and an unattributable forced balance. None of them is a defect in the implemented rules, and all of them are stated in §1.4 so that a reader can price them before using the contract."))

CONTENT["7.1 Conclusion"] = [
    ("p", "FreelanceFlow implements the escrow described in the proposal with one contract, three state-changing functions and a three-state lifecycle, and it does so without an owner, a backend, an oracle or any third-party code beyond a reentrancy guard. The objectives in §1.2 are discharged by evidence rather than by assertion: creation and validation by T-C01 to T-C07, the lifecycle and its boundaries by T-R01 to T-R04 and T-F01 to T-F03, repetition and isolation by T-S01 to T-S04, Ether handling by T-E02 to T-E07, and auditability by T-V01."),
    ("p", "The measured results are: 31 tests passing, 100% statement, branch, function and line coverage of the contract, deployment at 540,488 gas with 2,153 bytes of deployed bytecode, a Slither pass that produced five informational results and no exploitable path, and a Sepolia deployment whose source is verified on Etherscan (address and links in §4.2). The security review also surfaced two residual risks and one process defect in its own evidence chain; all three are documented, and the process defect was fixed and re-verified."),
    ("p", "The lessons are specific rather than general. Terminal states removed an entire category of bug — there is nowhere for a second payout to go — and the zero-value enum forced the existence check to move to the client address, a detail that would have been easy to miss without the boundary tests. Writing the test suite before the deployment exposed the difference between “reverts” and “reverts and leaves balances unchanged”, which is the property that actually protects a deposit. And running the analyzer on stale artifacts taught the least obvious lesson of the project: the provenance of the evidence matters as much as the evidence, which is why the report records the clean-and-recompile step instead of omitting it."),
    ("p", "The limitations are the ones the scope accepted: the client decides whether to pay, there is no arbitration, refunds are never automatic, and the contract cannot assess the work. On a test network with no value at stake these are honest boundaries of a well-scoped prototype rather than defects; on mainnet they would be the first things to fix."),
]

CONTENT["7.2 Future Work"] = [
    ("bullets", [
        "Neutral arbitration. Introduce an optional arbiter — a bonded third party or a small multi-signature panel — that can rule only on a disputed order and only within a bounded window, with its own stake at risk. This is the single change that would most improve fairness, and it can be added without giving the arbiter any power over undisputed orders.",
        "A freelancer claim path. Allow the freelancer to claim after a grace period following the deadline if the client has neither released nor refunded, which removes the “funds locked by inaction” limitation (T-S04) at the cost of one more state and a second time boundary.",
        "Milestones and partial release. Split an order into stages with independent amounts and deadlines, so a long engagement can be paid incrementally; this needs a per-order stage array and a loop-free release per stage to stay DoS-safe.",
        "ERC-20 support and fee accounting. Accept an allow-listed token using SafeERC20, and deduct a protocol fee to a treasury address, which would require deciding whether the fee is taken from the deposit or added by the client.",
        "Off-chain documents on IPFS. Store a CID beside the hash so the statement of work can be retrieved, with client-side encryption so that content is not public; the contract would keep only the commitment, preserving the current privacy property.",
        "Interface and observability. A minimal web front end and a subgraph indexing the three events would make the audit property usable by non-technical parties, without changing the contract at all.",
        "Process hardening. Continuous integration that runs compile, test, coverage and Slither on every push, and a second deployment to a fresh address after any source change, so that the artifact-provenance problem found as F-06 cannot recur.",
    ]),
]

REFS_AFTER = []

APPENDICES = {}

APPENDICES["Appendix A: Complete Solidity Source Code"] = [
    ("p", "The complete source as submitted and as deployed, contracts/FreelanceFlow.sol (227 lines). Line numbers in §3.4 and §6.2 refer to this listing."),
    ("code", read_lines(CONTRACT_SRC)),
]

APPENDICES["Appendix B: Deployment Scripts and Configuration"] = [
    ("p", "Repository layout of the submission package: report.pdf and README.md at the root; contracts/FreelanceFlow.sol and contracts/mocks/; test/FreelanceFlow.test.js plus test/test-output.txt and test/gas-report.txt; scripts/deploy.js, scripts/interact.js and scripts/make-figures.ps1; deployment/deployment-information.txt and the JSON record; audit/slither-report.txt and audit/slither-report.json; screenshots/."),
    ("p", "hardhat.config.js. The three values in capitals at the top are the ones that must also appear in the verification settings; everything else is derived from them."),
    ("code", read_lines(CONFIG_SRC)),
    ("p", "scripts/deploy.js (deployment and record writing, excerpt). The compiler and optimizer settings are read back from the build-info file rather than repeated, so the record cannot disagree with the artifact:"),
    ("code", read_lines(DEPLOY_SRC)[76:143]),
    ("p", "Package scripts, package.json:"),
    ("code", ["\"compile\": \"hardhat compile\",", "\"test\": \"hardhat test\",", "\"coverage\": \"hardhat coverage\",",
              "\"deploy:local\": \"hardhat run scripts/deploy.js --network localhost\",",
              "\"deploy:sepolia\": \"hardhat run scripts/deploy.js --network sepolia\",",
              "\"verify:sepolia\": \"hardhat verify --network sepolia\",",
              "\"interact:sepolia\": \"hardhat run scripts/interact.js --network sepolia\""]),
]

APPENDICES["Appendix C: Test Code and Selected Outputs"] = [
    ("p", "Representative tests. T-C01 checks creation against four independent observations — event arguments, both balance deltas, and the stored record — so a partial failure cannot pass unnoticed:"),
    ("code", read_lines(TEST_SRC)[66:88]),
    ("p", "T-E03 arms a hostile client contract and attempts a nested refund; the assertion is not only that the call reverts but that both balances are unchanged afterwards:"),
    ("code", read_lines(TEST_SRC)[426:447]),
    ("p", "Complete run output (npm test, 31 tests) and the coverage summary (npm run coverage), as archived in test/test-output.txt:"),
    ("code", [
        "FreelanceFlow",
        "  Deployment            T-D01                                        ✓",
        "  createOrder - positive      T-C01, T-C02                           ✓✓",
        "  createOrder - validation    T-C03, T-C04, T-C05, T-C06, T-C07      ✓✓✓✓✓",
        "  Access control              T-A01, T-A02, T-A03, T-A04             ✓✓✓✓",
        "  release                     T-R01, T-R02, T-R03, T-R04             ✓✓✓✓",
        "  refundAfterDeadline         T-F01, T-F02, T-F03                    ✓✓✓",
        "  State and repetition        T-S01, T-S02, T-S03, T-S04             ✓✓✓✓",
        "  Unknown orders / Ether      T-E01 … T-E07                          ✓✓✓✓✓✓✓",
        "  Event auditability          T-V01                                  ✓",
        "",
        "  31 passing (968ms)",
        "",
        "--------------------------|----------|----------|----------|----------|",
        "File                      |  % Stmts | % Branch |  % Funcs |  % Lines |",
        "--------------------------|----------|----------|----------|----------|",
        " contracts\\               |      100 |      100 |      100 |      100 |",
        "  FreelanceFlow.sol       |      100 |      100 |      100 |      100 |",
        " contracts\\mocks\\         |      100 |       50 |      100 |      100 |",
        " All files                 |      100 |    94.12 |      100 |      100 |",
        "--------------------------|----------|----------|----------|----------|",
    ]),
    ("p", "The full test source is contracts-side evidence in the package at test/FreelanceFlow.test.js; the complete, unedited terminal output is in test/test-output.txt."),
]

APPENDICES["Appendix D: Security-Analysis Output"] = [
    ("p", "Verbatim Slither output with tool version, command and exclusions, as archived in audit/slither-report.txt. The machine-readable form is audit/slither-report.json, which retains the detector identifiers and element references used in the findings table."),
    ("code", read_lines(SLITHER_SRC)),
    ("p", "Reading the output: the timestamp detector lists three comparisons, which are the same business rule seen from creation, release and refund; the low-level-calls detector lists the two payout calls. Neither detector's presence is evidence of a vulnerability on its own — that judgement is made in §6.2, where each instance is mapped to a control or an accepted risk, and in the tests that exercise the resulting behaviour."),
]

APPENDICES["Appendix E: Etherscan and Transaction Evidence"] = [
    ("p", "Evidence captured after the Sepolia deployment. The values are the same ones recorded in deployment/deployment-information.txt; the screenshots are attached in the submission package."),
    ("table", ["Item", "Value / file"], [
        ("Contract address", "[[CONTRACT_ADDRESS]]"),
        ("Deployment transaction", "[[TX_HASH]] (block [[BLOCK_NUMBER]])"),
        ("Deployer", "[[DEPLOYER_ADDRESS]]"),
        ("Verified source", "[[ETHERSCAN_URL]]"),
        ("Deployment screenshot", "screenshots/deployment.png — transaction status, contract address, block number"),
        ("Verification screenshot", "screenshots/verification.png — exact-match badge, compiler and optimizer panel"),
        ("Testing screenshot", "screenshots/testing.png — npm test and coverage summary"),
    ], [4.4, 12.2], 8.4),
    ("p", "Each screenshot is named for the single claim it supports: the deployment image shows that the address exists and was produced by the recorded transaction; the verification image shows that the bytecode at that address matches this source with the settings in §4.1; the testing image shows the suite passing on the submitted code. Screenshots are used as corroboration of records that also exist as hashes and files, never as the only evidence."),
]

APPENDICES["Appendix F: Additional Diagrams or Metadata"] = [
    ("p", "Order metadata example. Order 1 created in the tests, as returned by getOrder and by the OrderCreated log:"),
    ("table", ["Field", "Value"], [
        ("orderId", "1"),
        ("client", "0x… (first signer of the fixture)"),
        ("freelancer", "0x… (third signer of the fixture)"),
        ("amount", "1 ETH = 1,000,000,000,000,000,000 wei"),
        ("deadline", "creation timestamp + 7 days"),
        ("referenceHash", "0xa3dcafc5c987fe8461349f4eb475051ab6f882f5d40a98d6eeb010ee4249ece9 = keccak256(\"SOW-2026-001\")"),
        ("status", "Funded (0)"),
    ], [3.4, 13.2], 8.4),
    ("p", "The example hash is the keccak256 of a short synthetic string, which is exactly the kind of low-entropy value that must not be used for a real agreement: it would be recovered by brute force in a moment. Real orders hash a document with sufficient entropy, and the off-chain document, not the hash, carries the content."),
    ("p", "Gas measurements and the two report figures are generated by scripts/make-figures.ps1 and the gas reporter respectively, so the diagrams in §2.1 and §2.3 and the table in §5.3 are reproducible from the repository rather than drawn once by hand."),
]


# ---------------------------------------------------------------------------
# document assembly
# ---------------------------------------------------------------------------


CONTENT.update(APPENDICES)


def main():
    if not os.path.isdir(os.path.dirname(OUT)):
        os.makedirs(os.path.dirname(OUT), exist_ok=True)

    doc = Document(TEMPLATE)

    section = doc.sections[0]
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)

    # title page table
    for row in doc.tables[0].rows:
        label = row.cells[0].text.strip()
        if label in TITLE_ROWS:
            write_cell(row.cells[1], TITLE_ROWS[label], size=11)
            row.cells[1].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT

    for hp in section.header.paragraphs:
        for run in hp.runs:
            if "Final Project Report Template" in run.text:
                run.text = run.text.replace("Final Project Report Template", "Final Project Report")

    # subtitle on the cover
    for p in doc.paragraphs:
        if p.text.strip() == "Individual Project Template":
            fill_paragraph(p, "Individual Project", style=p.style.name, size=15, align="center")

    # remove the caption that tells the author to replace bracketed text
    for p in list(doc.paragraphs):
        if p.text.strip().startswith("Replace all bracketed instructions"):
            p._p.getparent().remove(p._p)
        if p.text.strip().startswith("Update the table in Word before exporting"):
            p._p.getparent().remove(p._p)

    current_key = None
    for kind, item in list(iter_body(doc)):
        if kind == "p":
            text = item.text.strip()
            style = item.style.name
            if style in ("Heading 1", "Heading 2"):
                current_key = text
                continue
            if text.startswith("[Write your response here"):
                blocks = CONTENT.get(current_key)
                if not blocks:
                    item._p.getparent().remove(item._p)
                    continue
                first = blocks[0]
                if first[0] == "p":
                    fill_paragraph(item, first[1])
                    cursor = item._p
                    rest = blocks[1:]
                else:
                    cursor = item._p.getprevious() or item._p
                    item._p.getparent().remove(item._p)
                    rest = blocks
                render_blocks(doc, cursor, rest)
                continue
            if text.startswith("[1] Author/Organisation"):
                # references list
                prev = item._p
                fill_paragraph(item, REFERENCES[0], size=9.5, align="left")
                cursor = item._p
                for ref in REFERENCES[1:]:
                    p = new_paragraph(doc, ref, size=9.5, align="left")
                    insert_after(p._p, cursor)
                    cursor = p._p
            for line in []:
                pass
        else:
            # guidance box tables: delete
            if len(item.rows) == 1 and len(item.columns) == 1 and item.rows[0].cells[0].text.strip().startswith("GUIDANCE"):
                item._tbl.getparent().remove(item._tbl)

    # fill the pre-existing data tables (identified by their header text)
    def table_by_header(headers):
        for table in doc.tables:
            if len(table.rows) == 0:
                continue
            texts = [c.text.strip() for c in table.rows[0].cells]
            if texts == headers:
                return table
        return None

    t = table_by_header(INTERFACE_HEADER)
    if t is not None:
        fill_table(t, INTERFACE_HEADER, INTERFACE_ROWS, [3.0, 2.6, 3.6, 3.4, 3.6], 8.2)
        render_blocks(doc, t._tbl, TRAILING["interface"])

    t = table_by_header(DEPLOY_CONFIG_HEADER)
    if t is not None:
        fill_table(t, DEPLOY_CONFIG_HEADER, DEPLOY_CONFIG_ROWS, [4.4, 12.2], 8.6)
        render_blocks(doc, t._tbl, TRAILING["config"])

    t = table_by_header(DEPLOY_INFO_HEADER)
    if t is not None:
        fill_table(t, DEPLOY_INFO_HEADER, DEPLOY_INFO_ROWS, [2.4, 4.8, 4.6, 4.8], 7.6)
        render_blocks(doc, t._tbl, TRAILING["deployinfo"])

    t = table_by_header(TEST_HEADER)
    if t is not None:
        fill_table(t, TEST_HEADER, TEST_ROWS, [1.4, 3.5, 4.0, 5.0, 1.7], 7.6)
        render_blocks(doc, t._tbl, TRAILING["tests"])

    t = table_by_header(FINDINGS_HEADER)
    if t is not None:
        fill_table(t, FINDINGS_HEADER, FINDINGS_ROWS, [2.4, 4.4, 2.9, 4.0, 3.1], 7.8)
        render_blocks(doc, t._tbl, TRAILING["findings"])

    doc.save(OUT)
    print("Saved", OUT)


if __name__ == "__main__":
    main()
