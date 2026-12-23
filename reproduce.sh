#!/bin/sh
# sh reproduce.sh         from the shared files: the tables, five of the six figures, the tests. Offline, no keys.
# sh reproduce.sh all     from the collected data as well: every number, and Figure 1 and Table 2, which quote web pages.
# Figures need a LaTeX installation with libertine, newtx, inconsolata and xcolor.
set -e
cd "$(dirname "$0")"
figures="setup first return answer replies"
run() {                                   # run modules at the same time, fail if one fails
    pids=""
    for m in "$@"; do python3 -m "$m" & pids="$pids $!"; done
    for p in $pids; do wait "$p"; done
}
if [ "$1" = all ]; then
    run side_experiment.analyze side_experiment.analyze_paired
    python3 -m analysis.analyze
    figures="teaser $figures"
fi
run analysis.make_tables analysis.from_shared_data $(for f in $figures; do echo "figures.fig_$f"; done)
python3 -m unittest discover -s tests -t .
