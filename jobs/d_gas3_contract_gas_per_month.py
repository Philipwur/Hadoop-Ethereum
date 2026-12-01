"""Part D, gas 3: gas sent to one contract per month.

By default the contract is the one that received the most value in part B.
Another address can be given with --address.

Input:  transactions (block_number, from_address, to_address, value, gas,
        gas_price, block_timestamp)
Output: [year, month] -> [number of transactions, total gas, mean gas]
"""
import time

from mrjob.job import MRJob

N_FIELDS = 7
TO_ADDRESS = 2
GAS = 4
TIMESTAMP = 6

TOP_CONTRACT = "0xaa1a6e3e6ef20068f7f8d8c835d2d22fd5116444"


class ContractGasPerMonth(MRJob):

    JOBCONF = {"mapreduce.job.reduces": "10"}

    def configure_args(self):
        super().configure_args()
        self.add_passthru_arg("--address", default=TOP_CONTRACT,
                              help="contract address to follow")

    def mapper(self, _, line):
        fields = line.split(",")
        if len(fields) != N_FIELDS or fields[TO_ADDRESS] != self.options.address:
            return
        try:
            stamp = time.gmtime(int(fields[TIMESTAMP]))
            gas = int(fields[GAS])
        except ValueError:  # damaged row
            return
        yield (time.strftime("%Y", stamp), time.strftime("%m", stamp)), (gas, 1)

    def combiner(self, month, pairs):
        total, count = 0, 0
        for gas, n in pairs:
            total += gas
            count += n
        yield month, (total, count)

    def reducer(self, month, pairs):
        total, count = 0, 0
        for gas, n in pairs:
            total += gas
            count += n
        yield month, (count, total, total / count)


if __name__ == "__main__":
    ContractGasPerMonth.run()
