#!/bin/bash
# Run one job on the university Hadoop cluster.
#
#   ./run.sh jobs/a1_transactions_per_month.py transactions out/a1
#
#   $1  job script
#   $2  dataset folder under /data/ethereum on HDFS (transactions, blocks, contracts)
#   $3  output folder on HDFS
python "$1" -r hadoop --output-dir "$3" --no-cat-output \
    "hdfs://andromeda.eecs.qmul.ac.uk/data/ethereum/$2"
