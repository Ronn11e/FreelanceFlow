# Draws the two report figures (architecture overview and order state machine)
# with System.Drawing, so the diagrams are reproducible without extra tooling.
# Usage:  pwsh -File scripts/make-figures.ps1
# Output: report/figures/figure1-architecture.png
#         report/figures/figure2-state-machine.png

Add-Type -AssemblyName System.Drawing

$OutDir = Join-Path $PSScriptRoot "..\report\figures"
if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }
$OutDir = (Resolve-Path $OutDir).Path

$Ink = [System.Drawing.Color]::FromArgb(32, 38, 48)
$Muted = [System.Drawing.Color]::FromArgb(96, 106, 120)
$Accent = [System.Drawing.Color]::FromArgb(20, 88, 160)
$AccentFill = [System.Drawing.Color]::FromArgb(232, 240, 250)
$GreenFill = [System.Drawing.Color]::FromArgb(232, 246, 236)
$GreenInk = [System.Drawing.Color]::FromArgb(28, 120, 70)
$AmberFill = [System.Drawing.Color]::FromArgb(252, 244, 232)
$AmberInk = [System.Drawing.Color]::FromArgb(150, 96, 20)
$GreyFill = [System.Drawing.Color]::FromArgb(246, 247, 249)

function New-Canvas($w, $h) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::ClearTypeGridFit
    $g.Clear([System.Drawing.Color]::White)
    return @($bmp, $g)
}

function Draw-Box {
    param($g, [int]$x, [int]$y, [int]$w, [int]$h, $fill, $border, [string]$title, [string[]]$lines, [int]$titleSize = 15, [int]$bodySize = 12)
    $rect = New-Object System.Drawing.Rectangle($x, $y, $w, $h)
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $r = 12
    $path.AddArc($x, $y, $r * 2, $r * 2, 180, 90)
    $path.AddArc($x + $w - $r * 2, $y, $r * 2, $r * 2, 270, 90)
    $path.AddArc($x + $w - $r * 2, $y + $h - $r * 2, $r * 2, $r * 2, 0, 90)
    $path.AddArc($x, $y + $h - $r * 2, $r * 2, $r * 2, 90, 90)
    $path.CloseFigure()

    $brush = New-Object System.Drawing.SolidBrush($fill)
    $g.FillPath($brush, $path)
    $pen = New-Object System.Drawing.Pen($border, 1.6)
    $g.DrawPath($pen, $path)

    $titleFont = New-Object System.Drawing.Font("Segoe UI", $titleSize, [System.Drawing.FontStyle]::Bold)
    $bodyFont = New-Object System.Drawing.Font("Segoe UI", $bodySize)
    $titleBrush = New-Object System.Drawing.SolidBrush($border)
    $bodyBrush = New-Object System.Drawing.SolidBrush($Ink)

    $g.DrawString($title, $titleFont, $titleBrush, ($x + 16), ($y + 10))

    $textRect = New-Object System.Drawing.RectangleF(($x + 16), ($y + 30 + $titleSize), ($w - 32), ($h - 40 - $titleSize))
    $fmt = New-Object System.Drawing.StringFormat
    $fmt.Trimming = [System.Drawing.StringTrimming]::EllipsisWord
    $g.DrawString(($lines -join "`n"), $bodyFont, $bodyBrush, $textRect, $fmt)

    $titleFont.Dispose(); $bodyFont.Dispose(); $titleBrush.Dispose(); $bodyBrush.Dispose()
    $brush.Dispose(); $pen.Dispose(); $path.Dispose()
}

function Draw-Arrow {
    param($g, [int]$x1, [int]$y1, [int]$x2, [int]$y2, [string]$label = "", [int]$labelSize = 11)
    $pen = New-Object System.Drawing.Pen($Accent, 2)
    $endCap = New-Object System.Drawing.Drawing2D.AdjustableArrowCap(5, 6)
    $pen.CustomEndCap = $endCap
    $g.DrawLine($pen, $x1, $y1, $x2, $y2)
    $pen.Dispose()
    if ($label -ne "") {
        $font = New-Object System.Drawing.Font("Segoe UI", $labelSize, [System.Drawing.FontStyle]::Italic)
        $brush = New-Object System.Drawing.SolidBrush($Accent)
        $size = $g.MeasureString($label, $font)
        $lx = ($x1 + $x2) / 2 - $size.Width / 2
        $ly = ($y1 + $y2) / 2 - $size.Height - 4
        $g.DrawString($label, $font, $brush, $lx, $ly)
        $font.Dispose(); $brush.Dispose()
    }
}

function Draw-Label {
    param($g, [float]$x, [float]$y, [string]$text, [int]$size = 12, $color = $Muted, $style = "Regular", [int]$width = 600)
    $font = New-Object System.Drawing.Font("Segoe UI", $size, [System.Enum]::Parse([System.Drawing.FontStyle], $style))
    $brush = New-Object System.Drawing.SolidBrush($color)
    $rect = New-Object System.Drawing.RectangleF($x, $y, $width, 200)
    $g.DrawString($text, $font, $brush, $rect)
    $font.Dispose(); $brush.Dispose()
}

function Draw-Badge {
    param($g, [int]$cx, [int]$cy, [string]$n)
    $b = New-Object System.Drawing.SolidBrush($Accent)
    $g.FillEllipse($b, ($cx - 13), ($cy - 13), 26, 26)
    $font = New-Object System.Drawing.Font("Segoe UI", 12, [System.Drawing.FontStyle]::Bold)
    $w = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White)
    $size = $g.MeasureString($n, $font)
    $g.DrawString($n, $font, $w, ($cx - $size.Width / 2), ($cy - $size.Height / 2))
    $font.Dispose(); $b.Dispose(); $w.Dispose()
}

# ---------------------------------------------------------------------------
# Figure 1 - architecture overview
# ---------------------------------------------------------------------------
$W = 1600; $H = 970
$bmp, $g = New-Canvas $W $H

# Outer testnet container
$netRect = New-Object System.Drawing.Rectangle(520, 60, 570, 810)
$netBrush = New-Object System.Drawing.SolidBrush($GreyFill)
$netPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(200, 206, 214), 1.6)
$g.FillRectangle($netBrush, $netRect)
$g.DrawRectangle($netPen, $netRect)
Draw-Label $g 540 74 "Ethereum Sepolia testnet  (chain ID 11155111, test ETH only)" 13 $Accent "Bold" 520
$netBrush.Dispose(); $netPen.Dispose()

# Actors (left)
Draw-Box $g 60 130 440 150 $AccentFill $Accent "Client (external account + MetaMask)" @(
    "Funds: createOrder{value} -> Funded order",
    "Settles: release (t < deadline) or",
    "refundAfterDeadline (t >= deadline)",
    "Only account allowed to move the deposit"
) 15 12

Draw-Box $g 60 380 440 140 $GreenFill $GreenInk "Freelancer (named payee)" @(
    "Receives the deposit when the client releases",
    "No on-chain rights: cannot release or refund",
    "Not required to sign any transaction"
) 15 12

Draw-Box $g 60 630 440 140 $GreyFill $Muted "Third party / auditor" @(
    "Reads getOrder(orderId) and public events",
    "Reconstructs the full order history from logs",
    "No write permission"
) 15 12

# Contract (centre)
Draw-Box $g 560 150 490 330 $AccentFill $Accent "FreelanceFlow.sol  (Solidity 0.8.24)" @(
    "createOrder(address freelancer, uint256 deadline,",
    "            bytes32 referenceHash) payable -> orderId",
    "release(uint256 orderId)",
    "refundAfterDeadline(uint256 orderId)",
    "getOrder(uint256 orderId) view -> Order",
    "",
    "Access control is evaluated per order:",
    "msg.sender == order.client",
    "No owner, admin, pause or upgrade role"
) 14 11

Draw-Box $g 560 505 490 138 $GreyFill $Muted "Persistent state" @(
    "uint256 orderCount",
    "mapping(uint256 => Order) _orders",
    "Order { client, freelancer, amount,",
    "        deadline, referenceHash, status }"
) 13 11

Draw-Box $g 560 660 490 85 $GreyFill $Muted "Events (audit trail)" @(
    "OrderCreated · OrderReleased · OrderRefunded"
) 13 11

Draw-Box $g 560 762 490 96 $AmberFill $AmberInk "Dependencies and guard rails" @(
    "OpenZeppelin ReentrancyGuard 5.0.2 (nonReentrant)",
    "No receive()/fallback: plain ETH transfers revert"
) 13 11

# Off-chain resources (right)
Draw-Box $g 1150 130 400 150 $GreyFill $Muted "Off-chain statement of work" @(
    "Scope, milestones and deliverables stay off-chain",
    "keccak256(document) -> bytes32 referenceHash",
    "No personal or confidential data on-chain"
) 14 12

Draw-Box $g 1150 330 400 140 $GreyFill $Muted "Hardhat toolchain" @(
    "deploy.js      deploy + write deployment record",
    "interact.js    show / create / release / refund",
    "31 tests       Mocha + Chai + network-helpers"
) 14 12

Draw-Box $g 1150 540 400 140 $GreyFill $Muted "Etherscan (Sepolia)" @(
    "Verified source and ABI",
    "Read/Write contract tabs",
    "Transaction and event history"
) 14 12

# Arrows, numbered to keep the layout readable
Draw-Arrow $g 500 205 556 205
Draw-Arrow $g 556 430 500 430
Draw-Arrow $g 556 700 500 700
Draw-Arrow $g 1150 205 1050 205
Draw-Arrow $g 1150 400 1050 400
Draw-Arrow $g 1150 610 1050 610

Draw-Badge $g 527 205 "1"
Draw-Badge $g 527 430 "2"
Draw-Badge $g 527 700 "3"
Draw-Badge $g 1100 205 "4"
Draw-Badge $g 1100 400 "5"
Draw-Badge $g 1100 610 "6"

Draw-Label $g 60 878 "Legend   1  createOrder{value} -> Funded order        2  OrderReleased: ETH paid to the freelancer        3  getOrder / public-event read access" 11.5 $Muted "Regular" 1400
Draw-Label $g 60 902 "            4  bytes32 referenceHash of the off-chain statement of work        5  deploy / test / verify scripts        6  verified source and ABI" 11.5 $Muted "Regular" 1400
Draw-Label $g 60 930 "Colour code: blue = participants and contract logic; green = payee; grey = state, tooling and read-only access." 11.5 $Muted "Italic" 1400

$bmp.Save((Join-Path $OutDir "figure1-architecture.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ---------------------------------------------------------------------------
# Figure 2 - order state machine
# ---------------------------------------------------------------------------
$W2 = 1600; $H2 = 700
$bmp2, $g2 = New-Canvas $W2 $H2

# Entry transition drawn first, label placed clear of the box
$pen0 = New-Object System.Drawing.Pen($Accent, 2)
$cap0 = New-Object System.Drawing.Drawing2D.AdjustableArrowCap(5, 6)
$pen0.CustomEndCap = $cap0
$g2.DrawLine($pen0, 120, 350, 474, 350)
$pen0.Dispose()
Draw-Label $g2 60 296 "createOrder{value}" 13 $Accent "Bold" 380
Draw-Label $g2 60 322 "client only · deadline > now · freelancer ≠ client" 11 $Muted "Regular" 400

Draw-Box $g2 480 280 330 140 $AccentFill $Accent "Funded" @(
    "ETH escrowed in the contract",
    "status = 0 (enum zero value)"
) 20 13

Draw-Box $g2 1050 110 440 150 $GreenFill $GreenInk "Released  (terminal)" @(
    "release() · client only · t < deadline",
    "emits OrderReleased · pays the freelancer once"
) 18 12

Draw-Box $g2 1050 430 440 150 $AmberFill $AmberInk "Refunded  (terminal)" @(
    "refundAfterDeadline() · client only · t >= deadline",
    "emits OrderRefunded · returns ETH to the client"
) 18 12

# transition arrows
$pen = New-Object System.Drawing.Pen($Accent, 2.2)
$cap = New-Object System.Drawing.Drawing2D.AdjustableArrowCap(5, 6)
$pen.CustomEndCap = $cap
$g2.DrawLine($pen, 812, 318, 1046, 196)
$g2.DrawLine($pen, 812, 384, 1046, 494)
$pen.Dispose()

Draw-Label $g2 826 138 "Funded -> Released" 12.5 $GreenInk "Bold" 300
Draw-Label $g2 826 162 "(t < deadline)" 11 $Muted "Regular" 300
Draw-Label $g2 826 462 "Funded -> Refunded" 12.5 $AmberInk "Bold" 300
Draw-Label $g2 826 486 "(t >= deadline)" 11 $Muted "Regular" 300

Draw-Label $g2 60 620 "Both terminal states reject any further release or refund with OrderNotFunded, so an order pays out at most once." 12 $Muted "Italic" 1200
Draw-Label $g2 60 648 "The two windows are disjoint: t < deadline (release) versus t >= deadline (refund). Nothing executes automatically." 12 $Muted "Italic" 1400

$bmp2.Save((Join-Path $OutDir "figure2-state-machine.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g2.Dispose(); $bmp2.Dispose()

Write-Output "Figures written to $OutDir"

