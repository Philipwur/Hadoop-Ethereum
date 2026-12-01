"""Part D, fork analysis: daily gas figures around the Constantinople fork.

The fork went live at the end of February 2019, so the job keeps the
transactions of February and March 2019 only.

Input:  transactions (block_number, from_address, to_address, value, gas,
        gas_price, block_timestamp)
Output: [year, month, day] -> [total gas, mean gas price, number of transactions]
"""
import time

from mrjob.job import MRJob

N_FIELDS = 7
GAS = 4
GAS_PRICE = 5
TIMESTAMP = 6

FORK_MONTHS = {("2019", "02"), ("2019", "03")}


class ForkDailyGas(MRJob):

    JOBCONF = {"mapreduce.job.reduces": "3"}

    def mapper(self, _, line):
        fields = line.split(",")
        if len(fields) != N_FIELDS:
            return
        try:
            stamp = time.gmtime(int(fields[TIMESTAMP]))
            gas = int(fields[GAS])
            gas_price = int(fields[GAS_PRICE])
        except ValueError:  # header or damaged row
            return
        year, month, day = time.strftime("%Y %m %d", stamp).split()
        if (year, month) in FORK_MONTHS:
            yield (year, month, day), (gas, gas_price, 1)

    def combiner(self, day, records):
        yield day, self._totals(records)

    def reducer(self, day, records):
        total_gas, total_price, count = self._totals(records)
        yield day, (total_gas, total_price / count, count)

    @staticmethod
    def _totals(records):
        total_gas, total_price, count = 0, 0, 0
        for gas, gas_price, n in records:
            total_gas += gas
            total_price += gas_price
            count += n
        return total_gas, total_price, count


if __name__ == "__main__":
    ForkDailyGas.run()
