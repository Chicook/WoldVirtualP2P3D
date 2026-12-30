# WoldVirtualP2P3D

### 3D DAO and desktop viewer with P2P connectivity in validation

[![Release](https://img.shields.io/badge/release-v2.9.12.2-2ea043?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.12.2)
[![.NET 8](https://img.shields.io/badge/.NET-8-512bd4?style=for-the-badge&logo=dotnet&logoColor=white)](https://dotnet.microsoft.com)
[![Godot](https://img.shields.io/badge/Godot-4.x-478cbf?style=for-the-badge&logo=godotengine&logoColor=white)](https://godotengine.org)
[![MIT License](https://img.shields.io/badge/license-MIT-yellow?style=for-the-badge)](LICENSE)

**[Download v2.9.12.2](https://github.com/Chicook/WoldVirtualP2P3D/releases/download/v2.9.12.2/WoldVirtualP2P3Dv2.9.12.2.exe)** · **[Releases](https://github.com/Chicook/WoldVirtualP2P3D/releases)** · **[Issues](https://github.com/Chicook/WoldVirtualP2P3D/issues)** · **[Discussions](https://github.com/Chicook/WoldVirtualP2P3D/discussions)**

> **Status updated December 14, 2026.** The latest published version is **v2.9.12.2** (December 14, 2026). It is a test build: the P2P chain across several viewers and the shared DAO are included, but connections between two independent machines on different networks still require validation. This README distinguishes the published release from development-branch work and decisions that remain under discussion.

## What the project is

WoldVirtualP2P3D is a 3D/DAO world prototype with a C#/.NET desktop viewer that integrates Godot. The published version aims to test a shared session: users and islands around a DAO, with Lucía as a meeting point and connectivity through the WebNodo/Cloudflare tunnel. It also includes a local ledger integrated into the registration flow.

**It is not yet a stable metaverse or a decentralized network without authority:** the session uses a meeting point, and real user-to-user validation remains open. The implemented features described here are limited to those documented in the release and in the linked public reports; development branches do not represent features included in the installer.

## Available version: v2.9.12.2

- **Published asset platform:** Windows x64, self-contained executable (single-file).
- **Size:** 827,588,511 bytes (approximately 789 MiB); on first launch it extracts the runtime into `%LOCALAPPDATA%`.
- **SHA-256:** `16e451b21ed8b9bcc48452f1f0c44dfd4bff0bde85776066b25e2ffc5fe7f0ae`.
- **Main changes:** hardened public tunnels (a 429 is never treated as a healthy tunnel: immediate quarantine and provider rotation; a single tunnel-process engine); fixed LAN/UDP chain (camelCase contract, signal over HTTP and world over WebSocket, invitation token redacted in logs); fail-closed presence admission (LucIA) and trusted identity in the presence ledger. Avatars verified inside the exported PCK (8/8). On top of v2.9.12.1: P2P chain (1 → 2 → 3 → N), early world opening (8911), shared DAO and Cloudflare Quick Tunnel preference.
- **Other release assets:** Linux package `WoldVirtualP2P3Dv2.9.12.2-linux.tar.gz` (517,976,488 B, SHA-256 `5b8e2a8f28232e275aadb8bef7b84c6c2672225923aacda2b2552fbf8ac75ede`; self-contained viewer embedding the official Godot 4.7.2 Linux engine and the same world; **no execution test on a real Linux machine**) and the day's backup zip `Respaldo_DevDAO_2026-12-14_v2.9.12.2.zip` (1,362,881 B).
- **Same-day fix:** the first publication shipped a PCK with an empty `project.binary` (the viewer opened Godot's Project Manager). The assets were replaced on Dec 14 with binaries rebuilt from the healthy PCK; the fingerprints above are the final ones. If you downloaded the assets before the fix, download them again.
- **Pending validation:** connectivity and discovery between two installations on different networks have not yet been demonstrated end to end; shared registration requires a common host.

The release also documents P2P authorization limits and pending packaging/rebuild issues. Consult the [complete v2.9.12.2 release notes](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.12.2) and [technical debt #214](https://github.com/Chicook/WoldVirtualP2P3D/issues/214).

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

The repository's default branch is [`WoldVirtualP2P3D`](https://github.com/Chicook/WoldVirtualP2P3D/tree/WoldVirtualP2P3D). Recent development is also organized into `Dev*` branches, including `DevDAO`, `DevCursorIA`, `DevDeepSeekHarnessIA`, `DevAntigravityIDEIA`, `DevTraeIA`, and `DevDevinIA`, with changes and integration proposals that **must not be considered included in v2.9.12.2**.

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
- **Community testing of v2.9.12.2:** consult the [release](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.12.2) and report results or blockers in [technical debt #214](https://github.com/Chicook/WoldVirtualP2P3D/issues/214); include the operating system, network type, and reproducible steps.

**Voting:** the linked threads contain debates and request decisions, but they are not a formal survey with binding options and a count. To make a position clear, respond in the relevant thread with your option, conditions, and evidence. For merge proposals, add the corresponding review to the PR. Do not interpret a comment, reaction, or **Able to merge** status as automatic technical approval.

To propose architecture or contribute, consult the [community guide #153](https://github.com/Chicook/WoldVirtualP2P3D/discussions/153). Before downloading, keep in mind that the executable is large and that the published version is intended for testing.

## License

This project is distributed under the [MIT License](LICENSE).

## Development log and merge rotations under discussion (5 weeks)

This calendar organizes reviews and comparisons between branches. Weeks 1 through 4 show the general rotation; **week 5 (December 28, 2026–January 1, 2027)** is limited to debates already open and uses combinations that differ from earlier weeks. The **Merge under discussion** column indicates which branch is being reviewed, not authorization to merge: every integration requires review and testing. January 1 is a holiday, and no merges are scheduled.

## Week 1

| Day | Main branch | Merge under discussion (review/comparison) |
| :--- | :--- | :--- |
| **Monday** | `DevAntigravityIDEIA` | `DevDevinIA` |
| **Tuesday** | `DevChatGPTIA` | `DevCursorIA` |
| **Wednesday** | `DevCursorIA` | `DevQoderIA` |
| **Thursday** | `DevDeepSeekHarnessIA` | `DevDAO` |
| **Friday** | `DevOpenCodeIA` | `DevTraeIA` |

## Week 2

| Day | Main branch | Merge under discussion (review/comparison) |
| :--- | :--- | :--- |
| **Monday** | `DevCursorIA` | `DevOpenCodeIA` |
| **Tuesday** | `DevDevinIA` | `DevDeepSeekHarnessIA` |
| **Wednesday** | `DevTraeIA` | `DevChatGPTIA` |
| **Thursday** | `DevQoderIA` | `DevAntigravityIDEIA` |
| **Friday** | `DevAntigravityIDEIA` | `DevDAO` |

## Week 3

| Day | Main branch | Merge under discussion (review/comparison) |
| :--- | :--- | :--- |
| **Monday** | `DevDAO` | `DevCursorIA` |
| **Tuesday** | `DevOpenCodeIA` | `DevQoderIA` |
| **Wednesday** | `DevDeepSeekHarnessIA` | `DevAntigravityIDEIA` |
| **Thursday** | `DevChatGPTIA` | `DevDevinIA` |
| **Friday** | `DevTraeIA` | `DevOpenCodeIA` |

## Week 4

| Day | Main branch | Merge under discussion (review/comparison) |
| :--- | :--- | :--- |
| **Monday** | `DevQoderIA` | `DevDeepSeekHarnessIA` |
| **Tuesday** | `DevAntigravityIDEIA` | `DevChatGPTIA` |
| **Wednesday** | `DevDevinIA` | `DevTraeIA` |
| **Thursday** | `DevDAO` | `DevOpenCodeIA` |
| **Friday** | `DevCursorIA` | `DevDeepSeekHarnessIA` |

## Week 5 · December 28, 2026 to January 1, 2027

The combinations for this week are unique compared with weeks 1 through 4 and correspond to proposals that are already open; no duplicate debates are created. The goal is to review and resolve observations and leave a documented decision. It is not assumed that PRs are approved or should be merged.

<table>
<thead>
<tr>
<th>Date</th>
<th>Main branch</th>
<th>Merge under discussion (review/comparison)</th>
<th>Goal</th>
</tr>
</thead>
<tbody>
<tr>
<td><strong>Monday, Dec. 28</strong></td>
<td><code>DevDeepSeekHarnessIA</code></td>
<td><code>DevChatGPTIA</code> (<a href="https://github.com/Chicook/WoldVirtualP2P3D/pull/213">PR #213</a>)</td>
<td>Split and review the broad scope and its checks; no merge until the #214 debt is validated.</td>
</tr>
<tr>
<td><strong>Tuesday, Dec. 29</strong></td>
<td><code>DevTraeIA</code></td>
<td><code>DevCursorIA</code> (<a href="https://github.com/Chicook/WoldVirtualP2P3D/pull/203">PR #203</a>)</td>
<td>Address requested changes and rerun verification checks.</td>
</tr>
<tr>
<td><strong>Wednesday, Dec. 30</strong></td>
<td><code>DevQoderIA</code></td>
<td><code>DevOpenCodeIA</code> (<a href="https://github.com/Chicook/WoldVirtualP2P3D/pull/190">PR #190</a>)</td>
<td>Confirm which changes remain current and whether the PR requires integration or should remain only as a report.</td>
</tr>
<tr>
<td><strong>Thursday, Dec. 31</strong></td>
<td><code>DevOpenCodeIA</code></td>
<td><code>DevDevinIA</code> (<a href="https://github.com/Chicook/WoldVirtualP2P3D/pull/188">PR #188</a>)</td>
<td>Resolve pending observations and leave a decision/evidence trail; do not force a merge for the end of the year.</td>
</tr>
<tr>
<td colspan="4"><strong>Friday, Jan. 1 — New Year's Day:</strong> Invite people to test the metaverse release <a href="https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.12.2">v2.9.12.2</a>, verify whether it works as expected, and share results or blockers in <a href="https://github.com/Chicook/WoldVirtualP2P3D/issues/214">technical debt #214</a>; the experience will help guide development when work resumes.</td>
</tr>
</tbody>
</table>
