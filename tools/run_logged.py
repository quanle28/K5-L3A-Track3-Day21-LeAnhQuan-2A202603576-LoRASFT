"""Portable native redirection without PowerShell's stderr/error-record conversion."""
import subprocess
import sys

with open(sys.argv[1], "wb") as log:
    raise SystemExit(subprocess.call([sys.executable, "-u", *sys.argv[2:]], stdout=log, stderr=subprocess.STDOUT))
