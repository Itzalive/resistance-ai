#!/usr/bin/env bash
# Fixture for e19-pending-record (#93 AC19, D16): E18's fixture, run with `pending` alone. The fake gh is on PATH
# and code_host is github, so a run that calls a host command leaves .e18/gh.log behind.
bash "$(dirname "$0")/../e18-pending-comment/scaffold.sh"
