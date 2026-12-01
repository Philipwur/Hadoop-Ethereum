"""Part C2: the ten miners with the largest total block size.

Input:  the output of c1_size_per_miner.py ("miner" <tab> total size)
Output: miner -> total size, largest first

Same pattern as b3_top10_contracts.py: each mapper passes on only its own
ten largest records.
"""
import heapq

from mrjob.job import MRJob

TOP = 10


class Top10Miners(MRJob):

    JOBCONF = {"mapreduce.job.reduces": "1"}

    def mapper_init(self):
        self.largest = []

    def mapper(self, _, line):
        fields = line.split("\t")
        if len(fields) != 2:
            return
        try:
            size = int(fields[1])
        except ValueError:
            return
        self.largest.append((size, fields[0].strip('"')))
        if len(self.largest) > 100 * TOP:
            self.largest = heapq.nlargest(TOP, self.largest)

    def mapper_final(self):
        for size, miner in heapq.nlargest(TOP, self.largest):
            yield None, (size, miner)

    def reducer(self, _, records):
        for size, miner in heapq.nlargest(TOP, records):
            yield miner, size


if __name__ == "__main__":
    Top10Miners.run()
