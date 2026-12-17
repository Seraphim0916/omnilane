"""Bounded retry only for an authenticated Desktop chain awaiting metadata."""
import contextlib
import io
import sys
import time

import caller_identity


def main(argv=None, **kwargs):
    for delay in (0, 0.15, 0.45):
        if delay:
            time.sleep(delay)
        detail = io.StringIO()
        with contextlib.redirect_stderr(detail):
            rc = caller_identity.main(argv, **kwargs)
        text = detail.getvalue()
        if rc != 3 or not any(line in text.splitlines() for line in (
            "omnilane: cannot read the caller identity: Antigravity executor_metadata is empty",
            "omnilane: cannot read the caller identity: Antigravity executor_metadata has no model field at protobuf path 10.1.28",
        )):
            sys.stderr.write(text)
            return rc
    print("Antigravity 尚未寫入可驗證的模型資料。未核發派工身分，請由主控直接處理已授權工作，待下一輪再查。", file=sys.stderr)
    return 75


if __name__ == "__main__":
    sys.exit(main())
