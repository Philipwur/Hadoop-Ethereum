"""Part B3: the ten contracts that received the most value.

Input:  the output of b2_join_contracts.py ("address" <tab> total value)
Output: address -> total value, largest first

Each mapper keeps only its own ten largest records, so the single reducer
sorts at most ten records per mapper and not the whole input.
"""
import heapq

from mrjob.job import MRJob

TOP = 10


class Top10Contracts(MRJob):

    JOBCONF = {"mapreduce.job.reduces": "1"}

    def mapper_init(self):
        self.largest = []

    def mapper(self, _, line):
        fields = line.split("\t")
        if len(fields) != 2:
            return
        try:
            value = int(fields[1])
        except ValueError:
            return
        self.largest.append((value, fields[0].strip('"')))
        if len(self.largest) > 100 * TOP:
            self.largest = heapq.nlargest(TOP, self.largest)

    def mapper_final(self):
        for value, address in heapq.nlargest(TOP, self.largest):
            yield None, (value, address)

    def reducer(self, _, records):
        for value, address in heapq.nlargest(TOP, records):
            yield address, value


if __name__ == "__main__":
    Top10Contracts.run()
