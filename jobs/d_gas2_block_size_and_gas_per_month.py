"""Part D, gas 2: mean block size and mean gas used per block, per month.

Input:  blocks (number, hash, miner, difficulty, size, gas_limit, gas_used,
        timestamp, transaction_count)
Output: [year, month] -> [mean block size in bytes, mean gas used]
"""
import time

from mrjob.job import MRJob

N_FIELDS = 9
SIZE = 4
GAS_USED = 6
TIMESTAMP = 7


class BlockSizeAndGasPerMonth(MRJob):

    JOBCONF = {"mapreduce.job.reduces": "8"}

    def mapper(self, _, line):
        fields = line.split(",")
        if len(fields) != N_FIELDS:
            return
        try:
            stamp = time.gmtime(int(fields[TIMESTAMP]))
            size = int(fields[SIZE])
            gas_used = int(fields[GAS_USED])
        except ValueError:  # header or damaged row
            return
        yield (time.strftime("%Y", stamp), time.strftime("%m", stamp)), (size, gas_used, 1)

    def combiner(self, month, records):
        yield month, self._totals(records)

    def reducer(self, month, records):
        total_size, total_gas, count = self._totals(records)
        yield month, (total_size / count, total_gas / count)

    @staticmethod
    def _totals(records):
        total_size, total_gas, count = 0, 0, 0
        for size, gas_used, n in records:
            total_size += size
            total_gas += gas_used
            count += n
        return total_size, total_gas, count


if __name__ == "__main__":
    BlockSizeAndGasPerMonth.run()
