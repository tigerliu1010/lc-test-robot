#!/usr/bin/env python3
"""Local QA records. Python 3.9+, standard library only. Never runs project code."""
import argparse
import json
import shutil
from collections import Counter
from datetime import date
from pathlib import Path

STATUS = ("通过", "失败", "阻塞", "未测", "仅评审")
LEVEL = ("P0", "P1", "P2", "P3")
KINDS = ("缺陷", "风险", "设计建议", "需求疑问", "测试障碍")
VIEWS = ("产品", "用户", "外部")
PLAN = ("target", "source", "steps", "expect")
META = ("app", "date", "level", "build", "scope", "tools", "verdict", "gaps")
ISSUE = ("grade", "kind", "title", "impact", "advice", "verify")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(row, keys, loc):
    require(isinstance(row, dict), f"{loc} 应为对象")
    for k in keys:
        require(isinstance(row.get(k), str) and row[k].strip(), f"{loc}.{k} 需要非空文本")


def objects(data, key):
    rows = data.get(key)
    require(isinstance(rows, dict), f"{key} 应为以编号为键的对象")
    for name, row in rows.items():
        require(name.strip() and isinstance(row, dict), f"{key} 编号或内容无效")
    return rows


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"重复字段或编号 {key}")
        result[key] = value
    return result


def read(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    require(isinstance(data, dict), "记录顶层应为对象")
    return data


def links(row, cases, loc):
    ids = row.get("cases")
    require(isinstance(ids, list) and ids, f"{loc}.cases 需要关联用例编号数组")
    for key in ids:
        require(isinstance(key, str) and key in cases, f"{loc} 引用了未知用例 {key}")
    return ids


def validate(d):
    fields(d, META, "run")
    require(d["level"] in ("L1", "L2", "L3"), "深度需为 L1/L2/L3")
    fields(d.get("review"), VIEWS, "review")
    cases = objects(d, "cases")
    require(cases, "需记录用例，无法执行时列出阻塞原因")
    for key, c in cases.items():
        fields(c, PLAN + ("status", "actual"), key)
        require(c["status"] in STATUS, f"{key} 状态无效")
        if c["status"] not in ("阻塞", "未测"):
            fields(c, ["evidence"], key)
        else:
            require(isinstance(c.get("evidence", ""), str), f"{key} 证据应为文本")
    seen = set()
    for key, f in objects(d, "issues").items():
        fields(f, ISSUE, key)
        require(f["grade"] in LEVEL and f["kind"] in KINDS, f"{key} 评级或类型无效")
        ids = links(f, cases, key)
        if f["kind"] == "缺陷":
            require(any(cases[i]["status"] == "失败" for i in ids), f"{key} 缺少失败用例")
        if f["kind"] in ("缺陷", "风险", "测试障碍", "需求疑问"):
            seen.update(ids)
    for key, case in cases.items():
        require(case["status"] != "失败" or key in seen, f"{key} 失败但未关联问题")
    prior = objects(d, "prior")
    for key, f in prior.items():
        fields(f, ("grade", "title"), key)
        require(f["grade"] in LEVEL, f"{key} 历史评级无效")
        original = f.get("failed", [])
        require(isinstance(original, list) and all(isinstance(t, str) for t in original),
                f"{key} 历史失败用例无效")
    for key, f in objects(d, "resolved").items():
        require(key in prior and key not in d["issues"], f"{key} 不是可关闭的历史项")
        fields(f, ["note"], key)
        tests = links(f, cases, key)
        require(set(prior[key].get("failed", [])) <= set(tests), f"{key} 需复测原失败用例")
        for test in tests:
            require(cases[test]["status"] == "通过", f"{key} 关闭需要通过的复测用例")
    fields(d, ["baseline"], "run")


def init(args):
    d = dict.fromkeys(META, "")
    d.update(app=args.app, date=date.today().isoformat(), level=args.level,
             review=dict.fromkeys(VIEWS, ""), cases={}, issues={}, resolved={},
             prior={}, baseline="无")
    if args.baseline:
        old = read(args.baseline)
        validate(old)
        require(old["app"] == args.app, "基线应用名不匹配")
        d["baseline"] = old["date"] + " · " + old["build"]
        for key, c in old["cases"].items():
            plan = {k: c[k] for k in PLAN}
            d["cases"][key] = dict(plan, status="未测", actual="本轮未执行", evidence="")
        for key, f in old["prior"].items():
            if key not in old["resolved"]:
                d["prior"][key] = f
        for key, f in old["issues"].items():
            failed = {i for i in f["cases"] if old["cases"][i]["status"] == "失败"}
            failed.update(old["prior"].get(key, {}).get("failed", []))
            d["prior"][key] = dict(grade=f["grade"], title=f["title"], failed=sorted(failed))
    return json.dumps(d, ensure_ascii=False, indent=2) + "\n"


def clean(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "&#124;").replace("\n", "<br>")


def render(d):
    validate(d)
    cases, issues, prior = d["cases"], d["issues"], d["prior"]
    counts = Counter(c["status"] for c in cases.values())
    grades = Counter(f["grade"] for f in issues.values())
    lines = [f'# {clean(d["app"])} · {d["level"]} 测试报告', "",
             f'{clean(d["date"])} · {clean(d["build"])}', "",
             "**结论**　" + clean(d["verdict"]), "",
             "**范围**　" + clean(d["scope"]), "",
             "**实际工具与环境**　" + clean(d["tools"]), "",
             "**边界和未测项**　" + clean(d["gaps"]), "",
             f'共 {len(cases)} 条用例　' + " · ".join(f"{s} {counts[s]}" for s in STATUS),
             "", f'本轮 {len(issues)} 项发现　' + " · ".join(f"{s} {grades[s]}" for s in LEVEL), ""]
    pending = [k for k, f in prior.items()
               if f["grade"] in ("P0", "P1") and k not in issues and k not in d["resolved"]]
    if pending:
        lines += ["**历史高风险未复核**　" + clean("、".join(pending)), ""]
    if not (counts["通过"] + counts["失败"]):
        lines += ["**本轮没有可判定通过或失败的动态测试结果。**", ""]
    elif counts["阻塞"] + counts["未测"] + counts["仅评审"]:
        lines += ["**部分用例缺少动态验证，详见用例表。**", ""]

    def table(header, rows):
        lines.append("| " + " | ".join(header) + " |")
        lines.append("|" + "---|" * len(header))
        for row in rows:
            lines.append("| " + " | ".join(map(clean, row)) + " |")
        lines.append("")

    lines += ["## 分级问题清单", ""]
    if not issues:
        lines += ["本轮没有登记新发现，结论仅限上述证据。", ""]
    else:
        ordered = sorted(issues.items(), key=lambda pair: pair[1]["grade"])
        table(["编号", "评级", "类型", "发现", "关联用例", "影响及评级依据"],
              ([k, f["grade"], f["kind"], f["title"], "、".join(f["cases"]), f["impact"]]
               for k, f in ordered))
        table(["编号", "改进与取舍", "如何验证"],
              ([k, f["advice"], f["verify"]] for k, f in ordered))
    lines += ["## 设计评审", ""]
    for v in VIEWS:
        lines += [f'**{v}视角**　{clean(d["review"][v])}', ""]
    lines += ["## 需求、场景和证据", ""]
    by_source = {}
    for key, case in cases.items():
        by_source.setdefault(case["source"], []).append(key)
    if len(by_source) < len(cases):
        table(["需求或依据", "关联用例", "覆盖情况"],
              ([source, "、".join(ids), " · ".join(f"{s} {n}" for s, n in
                Counter(cases[k]["status"] for k in ids).items())]
               for source, ids in by_source.items()))
    table(["用例", "目标", "依据", "前置与操作", "预期"],
          ([k] + [c[p] for p in PLAN] for k, c in cases.items()))
    table(["用例", "结论", "实际或原因", "证据及复跑线索"],
          ([k, c["status"], c["actual"], c.get("evidence") or "—"] for k, c in cases.items()))
    if d["baseline"] != "无" or prior:
        lines += ["## 相对基线的变化", "", clean(d["baseline"]), ""]
        changes = []
        for k, old in prior.items():
            if k in issues:
                grade = issues[k]["grade"]
                state = "仍存在" if grade == old["grade"] else "评级调整至 " + grade
            elif k in d["resolved"]:
                r = d["resolved"][k]
                state = "复测关闭 · " + "、".join(r["cases"]) + " · " + r["note"]
            else:
                state = "未复核，保留开放"
            changes.append([k, old["grade"], old["title"], state])
        changes.extend([k, "—", f["title"], "本轮新增"] for k, f in issues.items() if k not in prior)
        if changes:
            table(["编号", "原评级", "原问题或新增项", "状态"], changes)
        else:
            lines += ["两轮均无登记项。", ""]
    return "\n".join(lines)


def probe():
    markers = ["pubspec.yaml", "*.xcodeproj", "*.xcworkspace", "Package.swift",
               "settings.gradle*", "gradlew*", "hvigorfile.*", "app.json5", "oh-package.json5",
               "package.json", "playwright.config.*", "cypress.config.*", "*.sln*", "*.csproj",
               "ios", "macos", "android", "harmony", "ohos", "windows", "web", "test*", "integration_test"]
    commands = "flutter dart xcodebuild xcrun adb gradle hdc hvigor node npm pnpm yarn dotnet".split()
    print(json.dumps({"project": sorted({p.name for m in markers for p in Path.cwd().glob(m)}),
                      "PATH": [x for x in commands if shutil.which(x)]}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("probe")
    new = sub.add_parser("init")
    new.add_argument("output", type=Path)
    new.add_argument("--app", required=True)
    new.add_argument("--level", choices=["L1", "L2", "L3"], default="L2")
    new.add_argument("--baseline", type=Path)
    out = sub.add_parser("report")
    out.add_argument("input", type=Path)
    out.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "probe":
            return probe()
        result = init(args) if args.command == "init" else render(read(args.input))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as file:
            file.write(result)
        print(args.output)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
