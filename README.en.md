# LC- Test- Robot

[简体中文](README.md) · **English** · [Sample report](examples/sample-report.md) · [Releases](https://github.com/tigerliu1010/lc-test-robot/releases)

[![Skill checks](https://github.com/tigerliu1010/lc-test-robot/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/tigerliu1010/lc-test-robot/actions/workflows/ci.yml)

**Fully automated regression testing for vibe coding projects.** After you describe a feature change and Codex implements it, one prompt can take you from the latest diff to a test report. The skill designs cases, runs local tools, and links findings to evidence, severity ratings and usability recommendations.

```text
$lc-test-robot Test my latest changes. Find the affected flows, check everyday use, edge cases and error recovery, then tell me what should block release.
```

Even without a written spec, the skill can start from user tasks and the existing interface. It labels assumptions in the report. Full automation requires a runnable app, working test tools and the right permissions. The report flags checks that still need a physical device, manual approval or an unavailable external service.

Consider a notes app that allows three entries. The fourth entry is rejected exactly as specified. A usability review can still ask whether showing the remaining capacity earlier would save people time. The report keeps that suggestion separate from confirmed defects.

## Install

Download the skill ZIP from [Releases](https://github.com/tigerliu1010/lc-test-robot/releases). Extract the `lc-test-robot` folder into your Codex skills directory. The file `SKILL.md` should sit directly inside that folder. To track the main branch on macOS or Linux, clone the repository instead.

```sh
git clone https://github.com/tigerliu1010/lc-test-robot.git "${CODEX_HOME:-$HOME/.codex}/skills/lc-test-robot"
```

Check for an existing installation and local edits first. Open a new Codex chat in the app project and try one of these requests.

```text
$lc-test-robot Run an L1 check of the search fix. Delete an item, go back, and refresh.
$lc-test-robot Test the checkout flow against the PRD. Review it from a first-time buyer’s perspective and summarize in English.
$lc-test-robot Run an L3 release review covering account switching, data recovery, and accessibility. List untested paths.
```

The skill instructions and the Python report template are in Chinese. You can ask Codex for an English write-up. Keep the original field names and status values in JSON files used by the CLI.

## Choose a test depth

| Mode | When to use it | What to check |
| --- | --- | --- |
| L1 · Focused regression | Small fixes | Changed paths, existing tests and the highest-risk edge case |
| L2 · Standard regression (default) | Feature work | End-to-end tasks, limits, recovery and usability |
| L3 · Release review | Release candidates | Cross-platform behavior, persistence, performance, accessibility and product value |

The [platform guide](references/platforms.md) covers iPhone, iPad, macOS, Android, HarmonyOS, web and Windows. Coverage depends on the available devices, permissions, drivers and project setup. Skydive is optional. Reports distinguish real devices, emulators, browser viewports, component tests and static review.

## Explore the sample

The [sanitized report](examples/sample-report.md) follows a demo app with a three-note limit. Deleting a note and immediately saving another succeeds. Refreshing directly after deletion restores the removed note in both browser viewports. This leads to one high-severity defect and a separate suggestion about when to show the limit.

The [input record](examples/sample.json) and [observations](examples/observations.json) use synthetic text. From the repository root, regenerate the report alongside its evidence with Python 3.9+ and the standard library. Choose a fresh output name each time.

```sh
python3 scripts/robot.py report examples/sample.json examples/report.md
```

The [report CLI](scripts/robot.py) prepares and validates records. Codex runs the project’s own tests. The [case guide](references/cases.md) and [report guide](references/report.md) explain P0–P3 severity levels, evidence and baseline reuse. A new run clears old results and keeps unresolved issues open until retested.

## Verify the skill

```sh
python3 -B -m unittest discover -s tests -v
```

[GitHub Actions](https://github.com/tigerliu1010/lc-test-robot/actions/workflows/ci.yml) runs these checks on Linux, macOS and Windows. The checks exercise the reporting tools and sample files without accessing a device or an account.

## Privacy and licensing

Use test accounts, isolated environments and synthetic records. Get explicit authorization before sending data externally, making payments or changing production records. Remove credentials, identifying details and private product information from issue reports. Configure ignore rules in each project that stores test results.

Released under the [MIT License](LICENSE). Keep the copyright and permission notices when redistributing copies or substantial portions. Third-party tools and tested applications retain their own licenses.
