"""Part B1: total value received by every address, in Wei.

Input:  transactions (block_number, from_address, to_address, value, gas,
        gas_price, block_timestamp)
Output: to_address -> total value received

The output is the first input of b2_join_contracts.py.
"""
from mrjob.job import MRJob

N_FIELDS = 7
TO_ADDRESS = 2
VALUE = 3


class ValuePerAddress(MRJob):

    JOBCONF = {"mapreduce.job.reduces": "3"}

    def mapper(self, _, line):
        fields = line.split(",")
        if len(fields) != N_FIELDS:
            return
        try:
            value = int(fields[VALUE])
        except ValueError:  # header or damaged row
            return
        yield fields[TO_ADDRESS], value

    def combiner(self, address, values):
        yield address, sum(values)

    def reducer(self, address, values):
        yield address, sum(values)


if __name__ == "__main__":
    ValuePerAddress.run()
