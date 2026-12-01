"""Part A1: number of transactions per month.

Input:  transactions (block_number, from_address, to_address, value, gas,
        gas_price, block_timestamp)
Output: [year, month] -> number of transactions
"""
import time

from mrjob.job import MRJob

N_FIELDS = 7
TIMESTAMP = 6


class TransactionsPerMonth(MRJob):

    JOBCONF = {"mapreduce.job.reduces": "3"}

    def mapper(self, _, line):
        fields = line.split(",")
        if len(fields) != N_FIELDS:
            return
        try:
            stamp = time.gmtime(int(fields[TIMESTAMP]))
        except ValueError:  # header or damaged row
            return
        yield (time.strftime("%Y", stamp), time.strftime("%m", stamp)), 1

    def combiner(self, month, counts):
        yield month, sum(counts)

    def reducer(self, month, counts):
        yield month, sum(counts)


if __name__ == "__main__":
    TransactionsPerMonth.run()
