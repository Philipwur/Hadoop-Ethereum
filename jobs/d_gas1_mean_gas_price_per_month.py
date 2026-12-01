"""Part D, gas 1: mean gas price per month, in Wei.

Input:  transactions (block_number, from_address, to_address, value, gas,
        gas_price, block_timestamp)
Output: [year, month] -> mean gas price
"""
import time

from mrjob.job import MRJob

N_FIELDS = 7
GAS_PRICE = 5
TIMESTAMP = 6


class MeanGasPricePerMonth(MRJob):

    JOBCONF = {"mapreduce.job.reduces": "3"}

    def mapper(self, _, line):
        fields = line.split(",")
        if len(fields) != N_FIELDS:
            return
        try:
            stamp = time.gmtime(int(fields[TIMESTAMP]))
            gas_price = int(fields[GAS_PRICE])
        except ValueError:  # header or damaged row
            return
        yield (time.strftime("%Y", stamp), time.strftime("%m", stamp)), (gas_price, 1)

    def combiner(self, month, pairs):
        total, count = 0, 0
        for gas_price, n in pairs:
            total += gas_price
            count += n
        yield month, (total, count)

    def reducer(self, month, pairs):
        total, count = 0, 0
        for gas_price, n in pairs:
            total += gas_price
            count += n
        yield month, total / count


if __name__ == "__main__":
    MeanGasPricePerMonth.run()
