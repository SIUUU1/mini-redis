"""사용자 입력을 반복해서 읽고 실행하는 REPL."""

import sys

from .commands import CommandExecutor

try:
    import readline  # noqa: F401  방향키 편집과 이전 명령 불러오기 (없는 OS도 있다)
except ImportError:
    pass

PROMPT = "mini-redis> "


def run():
    """exit/quit 입력, Ctrl+D, Ctrl+C 중 하나가 들어올 때까지 반복한다."""
    # 잘못된 바이트가 섞여 들어와도 프로그램이 멈추지 않게 한다.
    sys.stdin.reconfigure(errors="replace")
    sys.stdout.reconfigure(errors="replace")

    executor = CommandExecutor()
    interactive = sys.stdin.isatty()
    while True:
        try:
            line = input(PROMPT).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not interactive:
            print(line)  # 파일을 입력으로 넘겼을 때도 명령어가 화면에 보이게 한다.
        if line.lower() in ("exit", "quit"):
            return
        if line == "" or line.startswith("#"):  # 빈 줄과 주석은 건너뛴다.
            continue
        print(executor.execute(line))

        message = executor.next_message()
        while message is not None:
            print(message)
            message = executor.next_message()
