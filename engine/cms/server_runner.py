"""engine/cms/server_runner.py — CMS background进程入口

由 CMSApp._start_background call, 从环境variablereadsite/主机/端口configuration, 
前台阻塞run APIServer, 进程被 SIGTERM/SIGKILL 时退出. 
"""
from __future__ import annotations

import os
import signal
import sys

# ensure项目根directory sys.path
_HERE = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from engine.cms.cms_app import CMSApp  # noqa: E402


def main():
    site = os.environ.get("SITECREAT_SITE")
    host = os.environ.get("SITECREAT_HOST", "127.0.0.1")
    port = int(os.environ.get("SITECREAT_PORT", "8080"))
    https = os.environ.get("SITECREAT_HTTPS") == "1"

    if not site:
        print("SITECREAT_SITE 环境variablesettings", file=sys.stderr)
        sys.exit(1)

    app = CMSApp(site, host=host, port=port)

    # register SIGTERM/SIGINT elegance退出
    def _shutdown(signum, frame):
        try:
            app.api.stop()
        finally:
            sys.exit(0)

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    # 前台阻塞start(_force=True skip PID check, 避免读父进程刚写的 PID file)
    print(f"[CMS] start: site={site} host={host} port={port} https={https}", flush=True)
    result = app.start(https=https, background=False, _force=True)
    if "error" in result:
        print(f"[CMS] startfailed: {result['error']}", file=sys.stderr, flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
