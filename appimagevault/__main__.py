import sys

from appimagevault import gui, system

system.setup_certificates()
if "--self-test" in sys.argv:
    from appimagevault import selftest
    sys.exit(selftest.run())
sys.exit(gui.run("browser" if "--browser" in sys.argv else "auto"))
