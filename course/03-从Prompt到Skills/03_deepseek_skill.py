"""每次生成一份整理计划。用户确认后，只在新建的项目副本里移动文件。"""

import filecmp
import json
import os
import shutil
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen


QUESTION = "帮我整理一下这个项目目录。"
USE_SKILL = False            # 改为 False，观察未加载团队规范时的计划
SHOW_SYSTEM_PROMPT = False  # 改为 True，查看实际发送的系统提示词

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "project"
SKILL = ROOT / "organize-project" / "SKILL.md"
BASE_PROMPT = """只生成整理计划。只返回一个 JSON 对象，包含清单中的每个文件。
键是原文件名，值是一个目标目录名，留在根目录用 "."。不要重命名或删除文件。"""


def ask(messages):
    body = {
        "model": "deepseek-flash",
        "messages": messages,
        "thinking": {"type": "disabled"},
    }
    request = Request(
        "https://api.deepseek.com/chat/completions",
        headers={
            "Authorization": "Bearer " + os.environ["DEEPSEEK_API_KEY"],
            "Content-Type": "application/json",
        },
        data=json.dumps(body).encode("utf-8"),
    )
    with urlopen(request, timeout=60) as response:
        choice = json.load(response)["choices"][0]
    if choice["finish_reason"] != "stop":
        raise SystemExit("模型回复未完成，停止演示。")
    return choice["message"]["content"].strip()


def make_plan(files):
    system_prompt = BASE_PROMPT
    if USE_SKILL:
        skill_text = SKILL.read_text(encoding="utf-8")
        _, skill_metadata, skill_body = skill_text.split("---\n", 2)

        # 先根据名称和用途选择 Skill，再把正文加入整理计划的提示词。
        selected = ask([
            {"role": "system", "content": "只回复匹配的 Skill 名称，不匹配回复 none。\n" + skill_metadata},
            {"role": "user", "content": QUESTION},
        ])
        if selected != SKILL.parent.name:
            raise SystemExit("未选中整理 Skill，未执行任何操作。")
        system_prompt = f"{BASE_PROMPT}\n\n{skill_body.strip()}"
        print("已加载", selected)
    else:
        print("未加载 Skill")

    if SHOW_SYSTEM_PROMPT:
        print(system_prompt)
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": QUESTION + "\n文件清单：" + json.dumps(files, ensure_ascii=False)},
    ]
    return json.loads(ask(messages))


def project_files():
    if PROJECT.resolve() != PROJECT or not PROJECT.is_dir():
        raise SystemExit("请使用本章自带的 project 目录。")
    return sorted(p.name for p in PROJECT.iterdir() if p.is_file() and not p.is_symlink())


def organize_copy(files, plan):
    # 只复制清单中的普通文件。副本目录由 Python 创建，模型不能指定路径。
    if files != project_files():
        raise SystemExit("目录清单已变化，请重新生成计划。")
    copy = Path(tempfile.mkdtemp(prefix="organized-", dir=ROOT))
    for name in files:
        shutil.copyfile(PROJECT / name, copy / name)
    for name in files:
        folder = plan[name]
        if folder == ".":
            continue
        target = copy / folder
        target.mkdir(exist_ok=True)
        (copy / name).rename(target / name)

    for name in files:
        result = copy / plan[name] / name
        if not filecmp.cmp(PROJECT / name, result, shallow=False):
            raise SystemExit(f"文件内容核对失败：{name}")
    print(f"已核对 {len(files)} 个文件，内容一致。副本位于 {copy}")


def main():
    if not os.environ.get("DEEPSEEK_API_KEY"):
        raise SystemExit("请先设置环境变量 DEEPSEEK_API_KEY。")
    files = project_files()
    print("用户", QUESTION, flush=True)
    plan = make_plan(files)
    if not isinstance(plan, dict) or set(plan) != set(files):
        raise SystemExit("计划与文件清单不一致，未执行。")

    print("\n整理计划")
    for name in files:
        folder = plan[name]
        print(f"  {name:<16} → {folder}")

    # 课堂示例只允许在这几个目录之间分类，不执行模型生成的命令。
    allowed = (".", "src", "tests", "docs", "assets")
    if any(folder not in allowed for folder in plan.values()):
        print("计划中含有演示范围外的目录，仅供对照，未执行。")
        return
    if input("\n在新副本中执行？输入 yes 确认，直接回车取消。 ").strip() != "yes":
        print("已取消，未改动文件。")
        return
    organize_copy(files, plan)


if __name__ == "__main__":
    try:
        main()
    except json.JSONDecodeError:
        raise SystemExit("未收到有效的 JSON，未执行。")
    except EOFError:
        raise SystemExit("未收到确认，未执行。")
    except OSError as error:
        raise SystemExit(f"演示中止，{error}")
