"""Part A2: mean value of a transaction per month, in Wei.

Input:  transactions (block_number, from_address, to_address, value, gas,
        gas_price, block_timestamp)
Output: [year, month] -> mean value
"""
import time

from mrjob.job import MRJob

N_FIELDS = 7
VALUE = 3
TIMESTAMP = 6


class MeanValuePerMonth(MRJob):

    JOBCONF = {"mapreduce.job.reduces": "3"}

    def mapper(self, _, line):
        fields = line.split(",")
        if len(fields) != N_FIELDS:
            return
        try:
            stamp = time.gmtime(int(fields[TIMESTAMP]))
            value = int(fields[VALUE])
        except ValueError:  # header or damaged row
            return
        yield (time.strftime("%Y", stamp), time.strftime("%m", stamp)), (value, 1)

    def combiner(self, month, pairs):
        # A mean cannot be combined, a sum and a count can.
        total, count = 0, 0
        for value, n in pairs:
            total += value
            count += n
        yield month, (total, count)

    def reducer(self, month, pairs):
        total, count = 0, 0
        for value, n in pairs:
            total += value
            count += n
        yield month, total / count


if __name__ == "__main__":
    MeanValuePerMonth.run()
