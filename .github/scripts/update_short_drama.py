#!/usr/bin/env python3
"""Sync an allowlisted set of XYQHiker short-drama rules."""
from __future__ import annotations

import json
from pathlib import Path

import json5
import requests

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "TV" / "azzj01.json"
RAW_BASE = "https://raw.githubusercontent.com/xyq254245/xyqonlinerule/main"
SOURCES = [
    ("短剧屋", "XYQHiker/短剧屋.json"),
    ("短剧五五", "XYQHiker/短剧五五.json"),
    ("速剧", "XYQHiker/速剧.json"),
]
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; TVbox-Duanju-Updater/1.0)"}


def main() -> None:
    config = json5.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))
    if not isinstance(config, dict) or not isinstance(config.get("sites"), list):
        raise RuntimeError("TV/azzj01.json 缺少有效的 sites 数组")

    changed = []
    successful = 0

    for name, source_path in SOURCES:
        url = f"{RAW_BASE}/{source_path}"
        try:
            response = requests.get(url, headers=HEADERS, timeout=25)
            response.raise_for_status()
            content = response.text.lstrip("\ufeff").rstrip() + "\n"
            rule = json5.loads(content)
            if not isinstance(rule, dict) or rule.get("规则名") != name:
                raise ValueError("规则内容或规则名不匹配")
            required = ("分类链接", "分类列表数组规则", "分类片单标题", "分类片单链接")
            if any(not rule.get(field) for field in required):
                raise ValueError("规则缺少必要的分类字段")
        except Exception as exc:
            print(f"::warning::跳过 {name}：{exc}")
            continue

        target = ROOT / "TV" / "xyq" / f"{name}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.read_text(encoding="utf-8") != content:
            target.write_text(content, encoding="utf-8")
            changed.append(str(target.relative_to(ROOT)))

        key = f"xyq_{name}"
        ext = f"./xyq/{name}.json"
        entry = {
            "key": key,
            "name": f"{name}-短剧",
            "type": 3,
            "api": "csp_XYQHiker",
            "searchable": 1,
            "quickSearch": 1,
            "filterable": 1,
            "ext": ext,
        }
        existing = next(
            (item for item in config["sites"]
             if isinstance(item, dict) and (item.get("key") == key or item.get("ext") == ext)),
            None,
        )
        if existing is None:
            config["sites"].append(entry)
            print(f"新增站点：{name}")
        else:
            # Update only the engine and rule path; preserve local labels and switches.
            existing["type"] = 3
            existing["api"] = "csp_XYQHiker"
            existing["ext"] = ext
            existing.setdefault("searchable", 1)
            existing.setdefault("quickSearch", 1)
            existing.setdefault("filterable", 1)
        successful += 1

    if successful == 0:
        raise RuntimeError("所有上游规则均获取或校验失败；本次不提交")

    updated_config = json.dumps(config, ensure_ascii=False, indent=4) + "\n"
    if CONFIG_PATH.read_text(encoding="utf-8-sig") != updated_config:
        CONFIG_PATH.write_text(updated_config, encoding="utf-8")
        changed.append("TV/azzj01.json")

    if changed:
        print("更新文件：")
        for path in changed:
            print(f" - {path}")
    else:
        print("所有规则均已是最新版本，无需提交。")


if __name__ == "__main__":
    main()
