#!/bin/bash
# Stops the kpub VM (images stay) without touching the global docker context.
set -eu
. "$(dirname "$0")/lib.sh"
colima_kpub stop -p "$PROFILE"
