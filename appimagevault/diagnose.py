"""Turn the output of an app that failed to open into advice a newcomer can act on."""
import re

KNOWN = [
    (r"libfuse\.so\.2|fusermount|AppImages require FUSE",
     "It needs FUSE 2, which this system seems to be missing. Install your distribution's FUSE 2 package "
     "(often called fuse2 or libfuse2), then try again."),
    (r"GLIBC(XX)?_[\d.]+'? not found",
     "It was built for a newer version of Linux than yours. Update your system, or look for an older release."),
    (r"error while loading shared libraries: ([^:\s]+)",
     "A system library it needs is missing: {0}. Install the package that provides it."),
    (r"SUID sandbox helper|chrome-sandbox|No usable sandbox",
     "Its security sandbox could not start on this system. Check the project's help pages. "
     "Avoid switching the sandbox off unless you understand the risk."),
    (r"could not (load|find) the Qt platform plugin|no Qt platform plugin",
     "It could not open a window with your desktop's display system. Check the project's help pages."),
    (r"Exec format error|cannot execute binary", "This file is not built for your type of computer."),
]


def explain(output, code):
    for pattern, advice in KNOWN:
        m = re.search(pattern, output, re.I)
        if m:
            return advice.format(re.sub(r"[^\w.+-]", "", m.group(1) or "") if "{0}" in advice else "")
    reason = f"it was stopped by signal {-code}" if code < 0 else f"error code {code}"
    return (f"It closed right away ({reason}). It may be a command-line tool that is used from a terminal, "
            "or it may not work on this system. Check the project's help pages.")
