#!/bin/sh
# The Settings button: Amazon's settings screen, which needs Amazon's side running (amazon.sh).
exec sh "$(dirname "$0")/amazon.sh" settings
