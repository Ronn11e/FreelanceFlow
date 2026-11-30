# 提交前人工审查清单（FreelanceFlow / CSIT5760）

用途：在按下提交按钮前，由你本人按本清单逐项打开文件核对。每项都写了"在哪看 / 应看到什么"，符合就打勾；不符就按末列处理。所有"应看到"的值取自当前文件实测，不是推测。

清单依据：`CSIT5760_Project_Guideline-1.pdf` §4–§17、`CSIT5760_Final_Project_Report_Template.docx`。

---

## A. 提交包与命名（guideline §11、§12）

- [ ] **A1 压缩包命名**：文件为 `21191905_LinYirong_CSIT5760_FinalProject.zip`，解压后根目录文件夹同名。格式须为 `StudentID_FullName_CSIT5760_FinalProject.zip`。
- [ ] **A2 包内条目数**：37 个文件；无 `node_modules/`、`artifacts/`、`cache/`、`coverage/`、`.env`、私钥或助记词。核对命令：`Expand-Archive` 后用 `Get-ChildItem -Recurse` 数条目。
- [ ] **A3 根目录必备件**：`report.pdf`、`README.md`、`contracts/`、`test/`、`deployment/`、`audit/`、`screenshots/` 七类齐全（此外还有 `report/`、`scripts/`、`REVIEW_CHECKLIST.md` 等附加件，属加分不属违规）。
- [ ] **A4 截图三张、文件名精确**：`screenshots/deployment.png`、`verification.png`、`testing.png`。
- [ ] **A5 压缩包可正常解压**：用资源管理器双击打开，确认无损坏、`report.pdf` 可直接打开（不要只看文件名）。

## B. 报告 PDF（guideline §9、§17）

打开 `report.pdf`（28 页，A4）。

- [ ] **B1 封面**：项目名 `FreelanceFlow: A Smart Contract Escrow for Digital Freelance Services`；学生 `Lin Yirong`；学号 `21191905`；讲师 `RAJKHOWA, Pritom`；提交日期 `30 November 2026`；仓库 `https://github.com/Ronn11e/FreelanceFlow`；网络 `Ethereum Sepolia (chain ID 11155111, test ETH only)`。**讲师姓名若与课程实际不符，这是唯一需要你亲自确认的字段。**
- [ ] **B2 结构**：目录后有 Ch1 Project Overview、Ch2 System Design、Ch3 Smart Contract Details、Ch4 Deployment on Testnet、Ch5 Test Cases and Validation、Ch6 Smart Contract Security Audit、Ch7 Conclusion and Future Work、References、Appendix A–F。页码与目录一致。
- [ ] **B3 §4.1 配置表**：网络 Sepolia / 11155111；编译器 solc 0.8.24；optimizer enabled, runs = 200；EVM paris；constructor arguments none；第三方代码仅 `@openzeppelin/contracts 5.0.2 — ReentrancyGuard`；部署工具 Hardhat 2.30.0；部署时间 `29 November 2026 17:03 UTC`。
- [ ] **B4 §4.2 部署表**：地址 `0x042B2FC847A82202f4cBEAC638f1d38FCda062b1`；tx `0x3a02bb61e3d1890e6f6ade7960a5a59b0f4cb25fad10d4dfc48232cbef0f8a24`；block `12238073`；URL `https://sepolia.etherscan.io/address/0x042B2FC847A82202f4cBEAC638f1d38FCda062b1#code`。与 `deployment/deployment-information.txt` 逐字符一致。
- [ ] **B5 §4.3 验证**：正文写明 exact-match 徽章、设置需与 §4.1 一致、截图文件名；页面上的徽章文字与你打开 Etherscan 看到的一致。
- [ ] **B6 §5.2 测试表**：31 行、每行 Status = Pass；覆盖 T-D01、T-C01–C07、T-A01–A04、T-R01–R04、T-F01–F03、T-S01–S04、T-E01–E07、T-V01。§5.3 给出 31 passing 与覆盖率证据。
- [ ] **B7 §6.2 findings 表**：F-01–F-06 六行，每行都有 ID、标题、severity、位置（行号）、影响、修复/接受、状态、复测证据。行号 L141/L168/L174/L190/L196 与 `contracts/FreelanceFlow.sol` 实际行一致。
- [ ] **B8 §6.3 人工复核**：至少覆盖 CEI、重入、访问控制、输入校验、防重复执行、Ether 处理、状态转换、DoS、时间戳、链上隐私、整数运算、紧急控制（并说明为何没有）。
- [ ] **B9 F-04 口径**（本轮已统一）：全文只应出现"每笔订单按记录金额结算；强制 ETH 会使总余额可能高于未结订单总额且无法归属/提取"，**不应**出现"余额恒等于 Funded 之和"这类等式。检索词：`balance equals the sum`、`invariant`。
- [ ] **B10 参考文献与附录**：References 8 条；Appendix A 完整源码、B 配置与部署脚本、C 测试用例+输出+覆盖率、D Slither 原始输出、E Etherscan/交易证据、F 元数据示例。
- [ ] **B11 末页检查单**：8 项全部 ☑，无 ☐ 残留。

## C. 合约、部署与验证（guideline §4.1、§5、§6）

- [ ] **C1 合约本体**：`pragma solidity 0.8.24`；227 行（含末尾空行）；无 `Ownable`/`AccessControl`/`pause`/升级入口；`createOrder` 四项校验在任何写入之前；两条取款路径均判 `msg.sender == order.client`。
- [ ] **C2 部署元数据 10 项**：`deployment/deployment-sepolia.json` 含 network、address、deployer、tx、block、compiler（含 long version）、optimizer+runs、EVM、tool、Etherscan URL；`deployment-information.txt` 为同值的人读版本。
- [ ] **C3 Etherscan 页面人工核对**：打开链接 → Contract 页应显示 **Source Code Verified — Exact Match**；Settings 区显示 `v0.8.24+commit.e11b9ed9`、`Optimization Enabled: Yes with 200 runs`、`EVM Version: paris`、`Other Settings: default evmVersion`；Constructor Arguments 为空；无 Library 链接。
- [ ] **C4 API 复核（可选）**：`https://api.etherscan.io/v2/api?chainid=11155111&module=contract&action=getsourcecode&address=0x042B…062b1&apikey=<你的key>` 返回 `status=1`、`SourceCode` 非空、`Proxy=0`。记录见 `audit/verification-proof.txt`。
- [ ] **C5 钱包合规**：部署钱包仅持有 Sepolia 测试 ETH；`.env` 未进包、未进 git 历史（`git log --all -- .env` 应为空）。

## D. 测试（guideline §7）

- [ ] **D1 实跑复现**：`npm install && npm test` → `31 passing`。
- [ ] **D2 归档输出**：`test/test-output.txt` 含 31 条用例、`31 passing`、覆盖率表 `FreelanceFlow.sol 100 | 100 | 100 | 100`、`All files ... 94.12`（低分支率来自 mock 的不可达分支）。
- [ ] **D3 gas 证据**：`test/gas-report.txt` 存在且为 `REPORT_GAS=true` 的表。
- [ ] **D4 用例分类**：正向（T-C01/C02、T-R01、T-F01）、负向（T-C03–C07、T-A01–A04）、边界与状态（T-C07、T-R02–R04、T-F02/F03、T-S01–S04）、Ether 异常（T-E02/E03/E06/E07）、事件（T-V01）均有对应。
- [ ] **D5 测试文档字段**：报告 §5.2 的 5 列承载 guideline 的 7 项字段（Purpose 与 Precondition、Expected 与 Actual 各合并一列），每格都写有 `Actual` 结果；若你想按最严格形式提交，可按 §H1 拆列后重导。

## E. 安全审计（guideline §8）

- [ ] **E1 范围与方法**：`audit/README.md` 写明 in scope 仅 `contracts/FreelanceFlow.sol`，mocks 与 OZ 库 out of scope 及理由；写明 Slither 版本 0.11.6、命令、可复现步骤。
- [ ] **E2 findings 字段**：F-01–F-06 每行 8 项齐全（ID、标题/描述、severity、位置、影响、修复、状态、复测证据）。
- [ ] **E3 工具结果解释**：`timestamp` 与 `low-level-calls` 两类均有"适用性/影响/已有控制/测试证据"的判断，并单列一节"哪些结果不适用"。
- [ ] **E4 人工复核**：11 行表格覆盖访问控制、CEI/重入、输入校验、重复执行、Ether、状态转换、DoS、链上隐私、整数、依赖、紧急控制。
- [ ] **E5 重测证据**：每条 finding 都指向具体测试编号；全文说明"修复后重跑 31/31、Slither 同结果"。
- [ ] **E6 原始输出**：`slither-report.txt` 为原样输出（含工具头），`slither-report.json` 为机读版；二者与报告 Appendix D 内容一致。

## F. README（guideline §10 的 14 项）

逐项在 `README.md` 中确认存在：

- [ ] F1 项目标题与摘要（文件开头，含姓名与学号）
- [ ] F2 软件前置条件（§2）
- [ ] F3 安装步骤（§3）
- [ ] F4 编译步骤（§4）
- [ ] F5 测试命令（§5）
- [ ] F6 部署步骤（§6）
- [ ] F7 已部署地址（§6 表：`0x042B…062b1`）
- [ ] F8 Etherscan 已验证链接（§7 与 §6 表）
- [ ] F9 外部库与精确版本（§11：OpenZeppelin 5.0.2 + 用途与取舍）
- [ ] F10 角色与账户假设（§9）
- [ ] F11 合约交互说明（§8：`node scripts/interact.js` 的 show/create/release/refund）
- [ ] F12 已知限制（§13）
- [ ] F13 安全考虑（§12 表）
- [ ] F14 目录树与实际文件一致（§1，含 audit/verification-proof.txt、report/ 全项）

## G. 合规与学术诚信（guideline §12–§15）

- [ ] **G1 无敏感信息**：包内无 `.env`、无私钥/助记词/真实 API key；`.env.example` 全为 `REPLACE_WITH_YOUR_*` 占位。
- [ ] **G2 第三方代码致谢**：README `## Acknowledgements` 明确 OpenZeppelin、Hardhat、Etherscan/Sepolia；报告 §2.4/§3.3 说明选用理由与安全假设。
- [ ] **G3 链上隐私**：合约只存两地址、金额、deadline、status、`bytes32` 哈希；报告 F-04/§1.4 提示低熵值不可上链。示例哈希为合成字符串。
- [ ] **G4 AI 使用披露（按课程政策）**：guideline §13 要求"where required by course policy"致谢 AI 辅助材料。当前 README 未写；若课程要求披露，请自行补一句（见 §H5）。

## H. 可选改进（不影响当前合规判定）

- [ ] **H1 测试表 7 列**：把 §5.2 的 `Purpose / precondition`、`Expected / actual` 拆成独立列；需改 `report/build_report.py` 的 `TEST_HEADER/TEST_ROWS` 后重建并重跑占位符填充与勾选。
- [ ] **H2 目录命名**：guideline 建议 `tests/` 与 `audit/security-report`；当前用 `test/` 与 `audit/README.md`，属"recommended"非强制，报告与 README 已解释，可不改。
- [ ] **H3 部署脚本位置**：guideline 建议 `deployment/deployment-script`；当前在 `scripts/deploy.js`，README 与报告均指向该文件，可不改。
- [ ] **H4 报告排版**：§5.2 表内 `setNextBlockTimestamp(deadline)` 被 Word 在单词中间断行，不影响阅读；若在意可加宽该列后重导。
- [ ] **H5 AI 披露**：若课程要求，在 README `Acknowledgements` 增加一句，例如 `Language-model assistance was used for drafting and consistency checks; all code, tests and analysis were reviewed and verified by the author.`

---

## 一次性复核命令（可选）

```powershell
cd E:\IT-SEM3\ip\FreelanceFlow
npm test                                     # 期望 31 passing
git status --porcelain                       # 期望无输出
(Get-Content contracts\FreelanceFlow.sol).Count   # 期望 226（含末行空行为 227 编号）
```

```powershell
$p="E:\IT-SEM3\ip\21191905_LinYirong_CSIT5760_FinalProject"
Get-ChildItem -LiteralPath $p -Recurse -File | Measure-Object   # 期望 Count = 37
Get-FileHash "$p\report.pdf","$p\report\CSIT5760_Final_Project_Report_LinYirong_21191905.pdf" -Algorithm SHA256
# 重打包后两者哈希应相同（当前源 PDF 为 4f124c53...dd1c；若报告再改，哈希随之变化）
```

## 结论栏（你签字用）

| 检查段 | 是否通过 | 备注 |
|---|---|---|
| A 包与命名 |  |  |
| B 报告 PDF |  |  |
| C 合约/部署/验证 |  |  |
| D 测试 |  |  |
| E 安全审计 |  |  |
| F README 14 项 |  |  |
| G 合规 |  |  |
| H 可选项 |  |  |
