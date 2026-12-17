#!/bin/bash
# Usage: memlog.sh <out.csv>  (samples every 5s until killed)
export LC_ALL=C LC_NUMERIC=C
echo "ts,used_gb,compressed_gb,free_gb,swapouts,ollama_rss_gb" > "$1"
while true; do
  vm_stat | awk -v ts="$(date +%s)" -v orss="$(ps -axo rss,comm | awk '/ollama/ {s+=$1} END {printf "%.2f", s/1048576}')" '
    /page size of/ {ps=$8}
    /Pages active/ {a=$3} /Pages wired/ {w=$4} /occupied by compressor/ {c=$5} /Pages free/ {f=$3} /Swapouts/ {so=$2}
    END {gsub("\\.","",a);gsub("\\.","",w);gsub("\\.","",c);gsub("\\.","",f);gsub("\\.","",so);
      printf "%s,%.2f,%.2f,%.2f,%s,%s\n", ts,(a+w+c)*ps/1073741824,c*ps/1073741824,f*ps/1073741824,so,orss}' >> "$1"
  sleep 5
done
