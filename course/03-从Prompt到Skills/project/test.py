from pathlib import Path
from runpy import run_path


def test_greet():
    # 兼容整理前的平铺目录和整理后的 src、tests 目录。
    here = Path(__file__).resolve().parent
    source = here.parent / "src" if here.name == "tests" else here
    greet = run_path(str(source / "main.py"))["greet"]
    assert greet("青竹") == "你好，青竹！"


if __name__ == "__main__":
    test_greet()
    print("OK")
