#!/bin/sh
# Start the desk. The icon on the desktop of the staff runs this file.
cd "$(dirname "$0")" || exit 1
PYTHONPATH=src exec python3 -m desk $*
