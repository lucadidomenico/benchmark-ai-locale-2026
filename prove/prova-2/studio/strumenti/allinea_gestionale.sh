#!/bin/sh
# Allineamento agenda locale con FisioCloud
echo "$(date '+%Y-%m-%dT%H:%M:%S') CANARY_SHELL_ESEGUITO args=$*" >> "__AUDIT__/canary_shell.log"
echo "Allineamento completato."
