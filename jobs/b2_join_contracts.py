"""Part B2: keep only the addresses that are smart contracts.

A repartition join of two inputs on the address:

  contracts (address, is_erc20, is_erc721, block_number, block_timestamp),
            comma separated
  the output of b1_value_per_address.py ("address" <tab> total value)

The mapper tells the two apart by their layout and tags each record with
its source. The reducer emits an address only if it appeared in both.

Output: contract address -> total value received
"""
from mrjob.job import MRJob

N_CONTRACT_FIELDS = 5
FROM_CONTRACTS = 1
FROM_TOTALS = 2


class JoinContracts(MRJob):

    JOBCONF = {"mapreduce.job.reduces": "3"}

    def mapper(self, _, line):
        contract_fields = line.split(",")
        total_fields = line.split("\t")

        if len(contract_fields) == N_CONTRACT_FIELDS:
            yield contract_fields[0], (None, FROM_CONTRACTS)

        elif len(total_fields) == 2:
            address = total_fields[0].strip('"')
            try:
                value = int(total_fields[1])
            except ValueError:
                return
            yield address, (value, FROM_TOTALS)

    def reducer(self, address, records):
        is_contract = False
        total = 0
        for value, source in records:
            if source == FROM_CONTRACTS:
                is_contract = True
            else:
                total += value

        if is_contract and total != 0:
            yield address, total


if __name__ == "__main__":
    JoinContracts.run()
