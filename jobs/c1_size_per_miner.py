"""Part C1: total size of the blocks mined by every miner, in bytes.

Input:  blocks (number, hash, miner, difficulty, size, gas_limit, gas_used,
        timestamp, transaction_count)
Output: miner -> total block size

The output is the input of c2_top10_miners.py.
"""
from mrjob.job import MRJob

N_FIELDS = 9
MINER = 2
SIZE = 4


class SizePerMiner(MRJob):

    JOBCONF = {"mapreduce.job.reduces": "3"}

    def mapper(self, _, line):
        fields = line.split(",")
        if len(fields) != N_FIELDS:
            return
        try:
            size = int(fields[SIZE])
        except ValueError:  # header or damaged row
            return
        yield fields[MINER], size

    def combiner(self, miner, sizes):
        yield miner, sum(sizes)

    def reducer(self, miner, sizes):
        yield miner, sum(sizes)


if __name__ == "__main__":
    SizePerMiner.run()
