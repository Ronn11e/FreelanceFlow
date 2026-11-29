# CSIT5760 Final Project — 交付物合规审查（FreelanceFlow）

审查对象：`E:\IT-SEM3\ip\FreelanceFlow`
对照依据：`CSIT5760_Project_Guideline-1.pdf`、`CSIT5760_Final_Project_Report_Template.docx`
审查日期：2026-11-29（截止 2026-11-30 23:59 HKT）

## 0. 一句话结论

代码、测试、安全分析、报告四块已经达到可提交水平；**唯一的硬缺口是 Sepolia 部署与 Etherscan 验证这一条链路**——它连带影响报告 §4、附录 E、README §6、截图和打包，而且必须用你自己的钱包和 API key 完成，我无法代做。

状态口径：✅ 已满足并附证据 ｜ ⚠️ 已满足但有一处需要你确认或措辞需收紧 ｜ ❌ 未完成，必须在提交前补齐

| # | 检查项 | 状态 | 说明 |
|---|---|---|---|
| 1 | Solidity 0.8.x 合约、职责清晰、访问控制、输入校验、防重复执行、事件、Ether 安全、状态转换有效 | ✅ | 227 行、0.8.24、十个自定义 error、三个事件、CEI + `nonReentrant` |
| 2 | NatSpec 文档、源码与部署字节码一致 | ⚠️ | NatSpec 齐全；artifacts 已 `clean + compile` 重建，"一致"要在部署验证后才能被证明 |
| 3 | Sepolia 部署 + 10 项元数据记录 | ❌ | 目前只有 `deployment/README.md`，无 `deployment-sepolia.json` / `deployment-information.txt` |
| 4 | Etherscan 精确匹配验证 | ❌ | 无地址，未验证 |
| 5 | 测试覆盖 positive / negative / boundary-state | ✅ | 31 个测试全通过，合约 100% 语句/分支/函数/行覆盖 |
| 6 | 测试文档 7 字段、截图不可作为唯一证据 | ⚠️ | 报告 §5.2 采用模板 5 列表（Expected / actual 合并成一列），字段信息齐全但未逐列分开，见 §5 建议 |
| 7 | 安全分析（工具 + 人工），findings 8 字段 + retest | ✅ | Slither 0.11.6 原始输出 + 人工复核，6 条 findings 均有 ID/severity/位置/影响/修复/状态/复测 |
| 8 | 报告按模板 Ch1–Ch7 + References + Appendix A–F | ✅ | 28 页 A4，目录已更新，附录 A–F 均有实质内容（8 个占位符待部署后填） |
| 9 | README 覆盖规定条目 | ⚠️ | 内容齐全，但 §1 目录树与实际文件不符（mocks 数量、缺 `report/` 与审计证据），已修正 |
| 10 | 打包命名与目录结构、不含私钥/`node_modules` | ❌ | 尚未打包；`.gitignore` 已排除 `.env` 与 `node_modules`，无 `.env` 文件在库内 |

## 1. 合约层（对应 guideline 的合约要求）

| 要求 | 现状与证据 | 判定 |
|---|---|---|
| Solidity 0.8.x | `pragma solidity 0.8.24`；`hardhat.config.js` 中 `SOLIDITY_VERSION = "0.8.24"` | ✅ |
| 职责清晰 | 三个状态变更函数（`createOrder` / `release` / `refundAfterDeadline`）+ 一个 view（`getOrder`），无其他外部入口 | ✅ |
| 访问控制 | 两条取款路径都要求 `msg.sender == order.client`，逐单判定；无 owner / admin / pause / upgrade | ✅ |
| 输入校验 | 零地址、client 与 freelancer 同址、零支付、非未来 deadline，四项全在首次写状态之前 | ✅ |
| 防重复执行 | 终态 enum（Released / Refunded）+ `Funded` 前置判断 + `nonReentrant`，三重冗余 | ✅ |
| 事件 | `OrderCreated` / `OrderReleased` / `OrderRefunded`，indexed 字段可支撑按单、按收款方的过滤 | ✅ |
| Ether 安全处理 | `call{value:}` + 返回值检查 + 失败整体 revert；无 `receive` / `fallback`，plain transfer 直接回滚 | ✅ |
| 有效状态转换 | 释放窗口 `t < deadline`、退款窗口 `t >= deadline`，互斥且无空隙 | ✅ |
| NatSpec | 合约、结构体、事件、错误、四个函数均有 `@notice` / `@dev` / `@param` / `@return` | ✅ |
| 源码与部署字节码一致 | `npx hardhat clean && npx hardhat compile` 后 artifacts 与源码一致；deployed 2,153 B / creation 2,190 B | ⚠️ |

关于最后一行的口径：现在能证明的是"仓库里的 artifacts 由当前源码按记录的设置生成"，不能证明"链上那份字节码就是它"。后者只能由 Etherscan 的 exact-match 徽章证明，所以第 3、4 项不完成，这一项在评审眼里就仍是悬空的。

## 2. 部署与验证（唯一的硬缺口）

`deployment/` 目录当前只有一个说明文件，缺两份记录；仓库无 `.env`、无 `.git`，`screenshots/` 目录不存在。报告 §4.2 表、附录 E 表、README §6 表中对应字段均为占位符：

`[[CONTRACT_ADDRESS]]` `[[TX_HASH]]` `[[BLOCK_NUMBER]]` `[[DEPLOYER_ADDRESS]]` `[[DEPLOYED_AT]]` `[[ETHERSCAN_URL]]` `[[REPO_URL]]` `[[SUBMISSION_DATE]]`

这十个元数据项（网络与 chain ID、合约地址、部署者、交易哈希、区块号、区块时间、编译器与优化器、EVM 版本、部署工具、验证状态）本来就是评分表里"部署证据"那一栏的采分点，缺一项就少一项，缺整条链路等于该栏归零。

## 3. 测试层

- `npm test`：**31 passing**，覆盖 T-D01、T-C01–C07、T-A01–A04、T-R01–R04、T-F01–F03、T-S01–S04、T-E01–E07、T-V01。
- `npm run coverage`：`FreelanceFlow.sol` 100% / 100% / 100% / 100%；仓库整体 branch 94.12%，低的那部分来自两个 mock 里故意不可达的分支，报告已解释。
- 证据文件：`test/test-output.txt`（测试 + 覆盖率原始输出）、`test/gas-report.txt`（`REPORT_GAS=true` 的 gas 表）。截图只作为佐证，不作为唯一证据，符合要求。
- 用例设计上，T-R02 / T-R03 与 T-F02 / T-F03 把"截止时间前后各一秒"的正反结果成对给出，T-E02 / T-E06 证明"付款失败不吞押金"，这三组是本项目测试部分最有说服力的地方，保持不变。

## 4. 安全分析层

Slither 0.11.6（solc 0.8.24，102 detectors，9 contracts）产出 5 条 informational：三处 `timestamp` 比较、两处 `low-level-calls`，无 high / medium。人工补充 F-04（forced ETH 无法 sweep）、F-05（client 单边控制）、F-06（旧 artifacts 导致的 `InvalidCompilation`）。原始输出与机读 JSON 落在 `audit/`，findings 表六行都带复测结论与对应测试编号，工具结果与人工结论分开标注，符合"工具 + 人工"的要求。

F-06 是流程类问题且已修复，保留在表里是加分项而不是扣分项：它说明审查在最后一步重新跑过，而不是拿旧证据交差。

## 5. 报告层

- 产物：`report/CSIT5760_Final_Project_Report_LinYirong_21191905.docx` + 同名 `.pdf`，28 页，A4、2 cm 边距，沿用官方模板的封面表、章节结构与六个附录。
- 图表：`report/figures/figure1-architecture.png`（架构与六条交互）、`figure2-state-machine.png`（三态与两段时间窗），正文有交叉引用，图注编号连续。
- 附录：A 完整源码、B `hardhat.config.js` + `deploy.js` + `package.json` scripts、C 两段代表用例 + 全量输出 + 覆盖率、D Slither 原始输出、E Etherscan 与交易证据表、F 订单元数据示例 + gas 与图表来源说明。
- 待办：8 个占位符需在部署后填（脚本已备好，见 §6 第 5 步）。
- 可选收尾：若要严格对齐 guideline 的"测试文档 7 字段"，可把 §5.2 表的 `Expected / actual` 拆成 `Expected`、`Actual`、`Status` 三列；不拆也能读，因为每格都写了 `Actual: same`，但拆开在形式上更保险。

## 6. 提交前必须完成的五步（都需要你的环境）

1. 建 `.env`（复制 `.env.example`），填 `SEPOLIA_RPC_URL`、`PRIVATE_KEY`（专用测试钱包）、`ETHERSCAN_API_KEY`。`.env` 已被 `.gitignore` 排除，不要提交。
2. 部署：`npm run deploy:sepolia`。脚本会把编译器/优化器设置从 build-info 读回，写出 `deployment/deployment-sepolia.json` 与 `deployment/deployment-information.txt`。
3. 验证：`npx hardhat verify --network sepolia <CONTRACT_ADDRESS>`，确认页面上是 exact-match 徽章而非 similar match。
4. 截图三张存入 `screenshots/`：`deployment.png`（交易页，含地址、区块号）、`verification.png`（验证徽章 + 设置面板）、`testing.png`（`npm test` + 覆盖率摘要）。
5. 填报告并导出 PDF：
   `.\scripts\fill-report-placeholders.ps1 -RepoUrl "https://github.com/<user>/<repo>"`
   它会替换全部占位符、更新目录、导出 PDF；若还有残留占位符会打印警告。
6. 打包：目录名 `21191905_LinYirong_CSIT5760_FinalProject/`，内含 `report.pdf`、`README.md`、`contracts/`、`test/`、`deployment/`、`audit/`、`screenshots/`，压缩为 `21191905_LinYirong_CSIT5760_FinalProject.zip`。不要带 `node_modules/`、`.env`、`artifacts/`、`cache/`（可带 `coverage/`，但不是必需）。

## 7. 本轮已代做的修改

| 文件 | 改动 |
|---|---|
| `audit/slither-report.txt` / `.json` | 补入 Slither 实测原始输出与元数据头（工具、命令、排除范围、日期） |
| `test/test-output.txt` / `gas-report.txt` | 落盘测试、覆盖率与 gas 原始输出，作为可复现证据 |
| `artifacts/`、`cache/` | `clean + compile` 重建，消除 `InvalidCompilation` |
| `report/build_report.py` | 报告生成脚本（模板填充、31 行测试表、6 条 findings、8 条参考文献、附录 A–F） |
| `report/*.docx` / `*.pdf` | 28 页报告，目录更新，附录与表格版式修复 |
| `report/figures/*.png` + `scripts/make-figures.ps1` | 两张图与其可复现脚本 |
| `scripts/fill-report-placeholders.ps1` | 新增：读部署 JSON → 替换 8 个占位符 → 更新目录 → 导出 PDF（已在副本上用假数据验证通过） |
| `README.md` | 修正 §1 目录树（补齐 4 个 mock、`report/`、审计与测试证据文件），补报告与占位符说明 |

## 8. 部署后复核（2026-11-30 02:00）

上表第 3、4、10 项已在部署后关闭，实测记录如下：

| 项 | 结果 |
|---|---|
| Sepolia 部署 | 合约 `0x042B2FC847A82202f4cBEAC638f1d38FCda062b1`，tx `0x3a02bb61…8a24`，block 12238073，2026-11-29 17:03 UTC，部署钱包 `0xb56F832d…8cf9A`（余额 0.2398 ETH，实际花费 0.0002 ETH） |
| Etherscan 验证 | **Exact Match**：`v0.8.24+commit.e11b9ed9`、Optimization `Yes with 200 runs`、`paris EvmVersion`，与 §4.1 表逐项一致 |
| 截图 | `screenshots/deployment.png`（交易页）、`verification.png`（Code 页徽章）、`testing.png`（`31 passing`） |
| 报告 | 8 个占位符全部替换，28 页，检查单 8 条已勾选 |
| 仓库 | `https://github.com/Ronn11e/FreelanceFlow`（public，35 个跟踪文件，无 `.env` / `node_modules`） |
| 打包 | `21191905_LinYirong_CSIT5760_FinalProject.zip`（1.65 MB，32 个条目，0 个禁带文件） |

过程中修掉的两个环境问题，记录备查：

1. **Etherscan 域名被污染**：本机 DNS 把它指向 `202.160.128.16`，直连必超时；Clash Verge 的实际代理端口是 **7897**（不是常见的 7890），`curl`/`node` 需要显式指定才会走代理。
2. **Etherscan 停用 V1 接口**：`hardhat.config.js` 里 `etherscan.apiKey` 原本是 `{ sepolia: KEY }` 的按网络写法，会被判定为 V1 而拒绝；改成单字符串（v2）后验证一次通过。此改动只影响验证通道，不影响编译与部署设置。
3. **PowerShell 7 把 ISO 日期自动转成 DateTime**，直接替换进 Word 会显示成 `11/29/2026 17:03:48`；脚本已改为显式按 `dd MMMM yyyy HH:mm UTC` 格式化。

## 9. 时间建议

距离截止不到 36 小时。优先顺序：**部署（第 2 步）→ 验证（第 3 步）→ 填占位符出 PDF（第 5 步）→ 截图（第 4 步）→ 打包（第 6 步）**。截图可以在验证之后补，报告与 PDF 必须在打包之前定稿；如果 RPC 或 faucet 出问题，先把报告 §4.2 与附录 E 的字段填成"未部署"并显式说明，也比留占位符交上去好——但那样第 3、4 项仍然是零分，所以部署应作为第一优先。
