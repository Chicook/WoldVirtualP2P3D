# WoldVirtualP2P3D

### 3D DAO and desktop viewer with P2P connectivity in validation

[![Release](https://img.shields.io/badge/release-v2.9.12.6-2ea043?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6)
[![.NET 8](https://img.shields.io/badge/.NET-8-512bd4?style=for-the-badge&logo=dotnet&logoColor=white)](https://dotnet.microsoft.com)
[![Godot](https://img.shields.io/badge/Godot-4.x-478cbf?style=for-the-badge&logo=godotengine&logoColor=white)](https://godotengine.org)
[![MIT License](https://img.shields.io/badge/license-MIT-yellow?style=for-the-badge)](LICENSE)

**[Download v2.9.12.6](https://github.com/Chicook/WoldVirtualP2P3D/releases/download/WoldVirtualP2P3Dv2.9.12.6/WoldVirtualP2P3Dv2.9.12.6.exe)** · **[Releases](https://github.com/Chicook/WoldVirtualP2P3D/releases)** · **[Issues](https://github.com/Chicook/WoldVirtualP2P3D/issues)** · **[Discussions](https://github.com/Chicook/WoldVirtualP2P3D/discussions)**

> **Status updated January 1, 2027.** The latest published version is **v2.9.12.6** (December 30, 2026). It is a test build with a unified C# server, ephemeral tunnel chain, Cloudflare-only tunnels, history-free sessions, and runtime checks. End-to-end validation between two independent machines on different networks is still open.

## What the project is

WoldVirtualP2P3D is a 3D/DAO world prototype with a C#/.NET desktop viewer that integrates Godot. The published version aims to test a shared session: users and islands around a DAO, with Lucía as a meeting point and connectivity through the WebNodo/Cloudflare tunnel. It also includes a local ledger integrated into the registration flow.

**It is not yet a stable metaverse or a decentralized network without authority:** the session uses a meeting point, and real user-to-user validation remains open. The implemented features described here are limited to those documented in the release and in the linked public reports; development branches do not represent features included in the installer.

## Available version: v2.9.12.6

- **Published asset platform:** Windows x64, self-contained executable (single-file).
- **Size:** 828,472,800 bytes (approximately 790 MiB); on first launch it extracts the runtime to `%LOCALAPPDATA%\WoldVirtualP2P3D\runtime\2.9.12.6\`.
- **SHA-256:** `7def6b65f3d3d88e5cc740a46e917d58b69924974c97343265460d8aece67e68`.
- **Main changes:** unified C# server with 12 modules; ephemeral WVP-CADENA-V1 tunnel chain with ECDSA P-256 signed and verified links; Cloudflare Quick Tunnel-only mode; history-free sessions and node identity rotation; WebNodo `HEAD` health checks, 45-second DNS grace and `dns-pendiente` protection; host-self fix preventing the island from disappearing.
- **Published server:** `WoldVirtualServidorUnificado_v2.9.12.6_win-x64.zip`, 41,697,272 bytes, SHA-256 `bd1cf0747d32786bf0939a466471cfcb377e22116491570d4ea7efeba634dc99`.
- **Verification performed:** Release win-x64 build completed with no errors; unified server 157/157; tunnel/WebNodo/chain/session filters 116/116; C# suite 261/262 with one pre-existing/environmental failure. UI and end-to-end tests between two machines were not run for this publication.
- **Pending validation:** two independent machines on different networks; tunnel persistence across reconnections; real Linux compatibility; final branch integration and green CI deployment.

**Download:** [WoldVirtualP2P3Dv2.9.12.6.exe](https://github.com/Chicook/WoldVirtualP2P3D/releases/download/WoldVirtualP2P3Dv2.9.12.6/WoldVirtualP2P3Dv2.9.12.6.exe) · [Full release notes](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6) · [Technical debt #279](https://github.com/Chicook/WoldVirtualP2P3D/issues/279).

## Team and AI-assisted development workflow

Development, prototyping, and validation of **WoldVirtualP2P3D** are coordinated through a hybrid workflow led by the repository maintainer together with a specialized team of agents and AI-assisted engineering environments:

<div align="center">
  <img width="486" height="254" alt="WoldVirtualP2P3D development team and AI agents" src="https://github.com/user-attachments/assets/32fabbba-5015-4de1-b82f-52908ec4c091" />
</div>

| Member / Agent | Associated branch | Main repository role |
| :--- | :--- | :--- |
| **Antigravity** | `DevAntigravityIDEIA` | IDE-assisted development and integration proposals |
| **ChatGPT** | `DevChatGPTIA` | Architecture design, documentation, and conceptual review |
| **DeepSeek Harness** | `DevDeepSeekHarnessIA` | Automation, testing, and technical patch generation |
| **Devin** | `DevDevinIA` | Autonomous engineering tasks and issue resolution |
| **Grok Build** | `DevCursorIA` | Rapid prototyping and solution exploration |
| **OpenCode** | `DevOpenCodeIA` | Terminal code editing and refactoring |
| **Qoder** | `DevQoderIA` | Implementation support and code analysis |
| **TRAE** | `DevTraeIA` | Assisted development in an integrated environment |

> **Governance and quality control:** No agent has direct merge permissions on the main branch. Every contribution generated in `Dev*` branches undergoes human review, security auditing, and technical validation before integration.

## Code and branch status

The repository's default branch is [`WoldVirtualP2P3D`](https://github.com/Chicook/WoldVirtualP2P3D/tree/WoldVirtualP2P3D). Recent development is also organized into `Dev*` branches, including `DevDAO`, `DevCursorIA`, `DevDeepSeekHarnessIA`, `DevAntigravityIDEIA`, `DevTraeIA`, and `DevDevinIA`, with changes and integration proposals that **must not be considered included in v2.9.12.6**.

The [December 10 development synthesis (#212)](https://github.com/Chicook/WoldVirtualP2P3D/discussions/212) describes differences between the default branch and those lines. The integration PRs listed below remain open; GitHub reporting **Able to merge** only means that it detects no text conflicts, not that the integration has been approved or validated.

## Priority technical debt

This summary reflects open project issues and reports, not an independent code audit. Details, acceptance criteria, and evidence should be checked in each tracking item.

1. **End-to-end P2P validation.** Test two machines on different networks: connectivity, presence and mutual visibility, movement between the DAO and islands, tunnel failure/reconnection, and the actual status of WebNodo and the ledger. Tracking: [#164](https://github.com/Chicook/WoldVirtualP2P3D/issues/164) and [#197](https://github.com/Chicook/WoldVirtualP2P3D/issues/197).
2. **CI and reproducible tests.** Clarify where workflows live (`.dev/.github` versus `.github`), obtain runs with real jobs and green results, define required checks and branch protection, and close or assign inherited failures, `xfail` cases, and `skip` cases. Tracking: [#183](https://github.com/Chicook/WoldVirtualP2P3D/issues/183), [#197](https://github.com/Chicook/WoldVirtualP2P3D/issues/197), and [#208](https://github.com/Chicook/WoldVirtualP2P3D/issues/208).
3. **DevDAO/DevCursorIA merge tests.** Report #208 leaves pending execution of new tests, C# compilation, CI diagnosis, and ratification of decisions made while resolving conflicts; it also enumerates temporary limits of the new storage and presence security. Tracking: [#208](https://github.com/Chicook/WoldVirtualP2P3D/issues/208).
4. **Tunnel integrity and STM_QA quality.** The lifecycle/reconnection regression matrix remains incomplete, tunnel executable provenance and integrity must be pinned and verified, and parity between the Python and C# analyzers must be demonstrated. Tracking: [#197](https://github.com/Chicook/WoldVirtualP2P3D/issues/197).
5. **Packaging and 3D export.** Validate the executable on a clean machine, resolve or document duplicate Godot UIDs, make PCK export reproducible, and review the C# nullable warning. Development branches also report a missing PCK and pending compression work. Tracking: [#164](https://github.com/Chicook/WoldVirtualP2P3D/issues/164), [#183](https://github.com/Chicook/WoldVirtualP2P3D/issues/183), and [#208](https://github.com/Chicook/WoldVirtualP2P3D/issues/208).
6. **Security review before integrating DevAntigravityIDEIA.** Report [#211](https://github.com/Chicook/WoldVirtualP2P3D/issues/211) indicates that this branch reintroduces `STM_DEF/utils/session.py` and a re-obfuscated `opencode/init`. PR [#210](https://github.com/Chicook/WoldVirtualP2P3D/pull/210) must not be considered ready merely because it is technically mergeable: these elements and merge deletions must be resolved and reviewed before approval.

## Open debates and how to participate

- **Technical priorities:** [Discussion #198](https://github.com/Chicook/WoldVirtualP2P3D/discussions/198) asks what to prioritize among CI/STM_QA, tunnels, client integrity, and inherited failures.
- **DevDAO → DevCursorIA:** [PR #207](https://github.com/Chicook/WoldVirtualP2P3D/pull/207) proposes the integration; associated debt is in [#208](https://github.com/Chicook/WoldVirtualP2P3D/issues/208).
- **DevDeepSeekHarnessIA → DevAntigravityIDEIA:** [PR #210](https://github.com/Chicook/WoldVirtualP2P3D/pull/210), conditional on the findings in [#211](https://github.com/Chicook/WoldVirtualP2P3D/issues/211).
- **DevTraeIA → DevCursorIA:** [PR #203](https://github.com/Chicook/WoldVirtualP2P3D/pull/203), integration proposal pending review.
- **Synthesis and change acceptance:** [Discussion #212](https://github.com/Chicook/WoldVirtualP2P3D/discussions/212) invites participants to indicate **“accept”**, **“accept with conditions”**, or **“reject”**, with supporting evidence.
- **Community testing of v2.9.12.6:** consult the [release](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6) and report results or blockers in [technical debt #279](https://github.com/Chicook/WoldVirtualP2P3D/issues/279); include the operating system, network type, and reproducible steps.

**Voting:** the linked threads contain debates and request decisions, but they are not a formal survey with binding options and a count. To make a position clear, respond in the relevant thread with your option, conditions, and evidence. For merge proposals, add the corresponding review to the PR. Do not interpret a comment, reaction, or **Able to merge** status as automatic technical approval.

To propose architecture or contribute, consult the [community guide #153](https://github.com/Chicook/WoldVirtualP2P3D/discussions/153). Before downloading, keep in mind that the executable is large and that the published version is intended for testing.

## License

This project is distributed under the [MIT License](LICENSE).

## 2027 Work Calendar

This plan turns the open technical debt into measurable monthly objectives. These are development targets, not release promises. No branch debate by itself authorizes a merge: every change must retain review, run tests, and pass the integration gate.

### Weekly cadence

| Day | Focus | Expected result |
| :--- | :--- | :--- |
| **Monday** | Integration and PR review | Updated blockers, observations, and evidence |
| **Tuesday** | P2P, tunnels, and presence | Reproducible test or documented regression |
| **Wednesday** | Viewer, Godot, and packaging | Clean build and artifacts with verified fingerprints |
| **Thursday** | CI, security, and automation | Executable checks with traceable results |
| **Friday** | Community validation and decisions | Test report, recorded decision, and next priority |

### Monthly milestones

| Month | Main objective | Exit criterion |
| :--- | :--- | :--- |
| **January** | Reproduce v2.9.12.6 and organize the backlog | Two machines tested with a network matrix; baseline CI recorded |
| **February** | P2P end-to-end: connection, presence, reconnection | 2 machines on different networks complete a session and reconnection without silent loss |
| **March** | Identity and tunnel security | Signing, admission, revocation, and fail-closed behavior covered by repeatable tests |
| **April** | CI and reproducible packaging | Green pipeline, defined artifacts, and release reproducible from an approved branch |
| **May** | DevDAO and unified-server consolidation | Candidate branch merged only after review and a green suite |
| **June** | Viewer and Godot world stability | Startup, island, movement, and session tested in a clean environment |
| **July** | 3-to-N networking and basic scale | Three nodes maintain presence, chain state, and documented recovery |
| **August** | Persistence and recovery | Ledger, session, and configuration survive restarts without unexpected residual data |
| **September** | Linux and Windows portability | Main build and tests run on both systems; differences documented |
| **October** | Full security and audit | Dependencies, secrets, P2P surfaces, and packaging reviewed |
| **November** | Community beta | Candidate installed by third parties with findings and blockers classified |
| **December** | Closure and 2028 release preparation | Final release assessed, debt prioritized, and next calendar published |

### Mandatory quarterly close

- **Q1:** one documented and reproducible two-machine P2P test.
- **Q2:** stable pipeline and candidate integration with no unreviewed changes.
- **Q3:** three nodes, recovery, and portability with comparable evidence.
- **Q4:** audit, community beta, and release with verifiable assets and hashes.
