"""Allow `python -m doomscroll_monkey` invocation."""

from doomscroll_monkey.main import main

if __name__ == "__main__":
    raise SystemExit(main())
