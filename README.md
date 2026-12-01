# Ethereum transaction analysis with Hadoop MapReduce

Coursework for the Big Data Processing module (ECS765P) of my MSc at Queen Mary University of London, 2022. Eleven MapReduce jobs, written in Python with [mrjob](https://mrjob.readthedocs.io), answer questions about the Ethereum blockchain from its start in August 2015 to June 2019. They ran on the university's Hadoop cluster against its copy of the chain on HDFS: about 487 million transactions.

I tidied the code in December 2026. The section "What changed in 2026" says what is different from the version I handed in. The results and the report are the ones from 2022.

## The data

Three comma-separated tables on HDFS:

| Table | Columns |
|---|---|
| `transactions` | block_number, from_address, to_address, value, gas, gas_price, block_timestamp |
| `blocks` | number, hash, miner, difficulty, size, gas_limit, gas_used, timestamp, transaction_count |
| `contracts` | address, is_erc20, is_erc721, block_number, block_timestamp |

Values are in Wei, sizes in bytes, timestamps in seconds since 1970.

## The jobs

| Job | Question | Input | 2022 output |
|---|---|---|---|
| `a1_transactions_per_month` | How many transactions were there each month? | transactions | `a1_transactions_per_month.txt` |
| `a2_mean_value_per_month` | What was the mean value of a transaction each month? | transactions | `a2_mean_value_per_month.txt` |
| `b1_value_per_address` | How much did every address receive in total? | transactions | too large to keep |
| `b2_join_contracts` | Which of those addresses are smart contracts? | contracts and the output of b1 | not kept |
| `b3_top10_contracts` | Which ten contracts received the most? | output of b2 | `b3_top10_contracts.txt` |
| `c1_size_per_miner` | What is the total size of the blocks each miner mined? | blocks | `c1_size_per_miner.txt` |
| `c2_top10_miners` | Which ten miners mined the most, by block size? | output of c1 | `c2_top10_miners.txt` |
| `d_gas1_mean_gas_price_per_month` | How did the gas price change over time? | transactions | `d_gas1_mean_gas_price_per_month.txt` |
| `d_gas2_block_size_and_gas_per_month` | Did blocks get larger and use more gas? | blocks | `d_gas2_block_size_and_gas_per_month.txt` |
| `d_gas3_contract_gas_per_month` | How much gas went to the most valuable contract each month? | transactions | `d_gas3_contract_gas_per_month.txt` |
| `d_fork_daily_gas` | Did the Constantinople fork of February 2019 change daily gas use? | transactions | `d_fork_daily_gas.txt` |

The jobs are in `jobs/` and the outputs in `results_2022/`. Part B is a chain of three jobs. The middle one is a repartition join: the mapper reads both inputs, tags each record with where it came from, and the reducer keeps an address only if it appears in both.

## Results

The original discussion is in [`report_2022.pdf`](report_2022.pdf). The figures below are redrawn from the 2022 outputs with `python figures.py`.

![Transactions per month and mean value of a transaction](figures/activity.png)

*Transactions per month (a) and the mean value of a transaction (b). Use took off in 2017 and peaked at 33.5 million transactions in January 2018, up from 85,609 in August 2015. Over the same years the mean transaction shrank from hundreds of ether to a few.*

![Top ten contracts and top ten miners](figures/top10.png)

*The ten contracts that received the most ether (a) and the ten miners with the largest total block size (b). The first contract, `0xaa1a6e3e6ef20068f7f8d8c835d2d22fd5116444`, received 84 million ether, almost twice the second. The first miner, `0xea674fdde714fd979de3edf0f56aa9716b898ec8`, produced 24 GB of blocks, ahead of the second with 15 GB.*

![Gas price, block size and gas used per block](figures/gas.png)

*Mean gas price (a), mean block size (b) and mean gas used per block (c), per month. The gas price fell from 160 Gwei in August 2015 to 15 Gwei in June 2019. Blocks grew from about 600 bytes to 25 kB, and the gas used per block levelled off near 7 million in 2018.*

![Daily figures around the Constantinople fork](figures/fork.png)

*Transactions (a), total gas (b) and mean gas price (c) per day in February and March 2019. The dashed line is the Constantinople fork of 28 February. Transactions and gas rise through both months with no step at the fork. The two spikes in (c) are single days on which the mean gas price was more than ten times the usual. The job gives the mean only, so it does not show what caused them.*

## Running the jobs

On the cluster, with the dataset folder and an output folder on HDFS:

```
./run.sh jobs/a1_transactions_per_month.py transactions out/a1
```

`b2_join_contracts.py` takes two inputs, the contracts table and the output folder of b1, so it is started by hand with both paths.

Locally, on any file with the same columns:

```
pip install -r requirements.txt
python jobs/a1_transactions_per_month.py sample.csv
python -m pytest
```

The tests run every job on a few made-up rows with mrjob's inline runner and compare the output with the same figure computed directly in Python. They cover the logic of the jobs. They do not show that the jobs run on a Hadoop cluster in their present form, see below.

## What changed in 2026

The version I handed in is in the history of this repository (commit `56a6470`). The changes since:

- **Names.** `Part_A_1.py` became `a1_transactions_per_month.py`, and so on. Column positions have names in place of bare numbers.
- **Error handling.** Every mapper was wrapped in `try: ... except: pass`, which hides any mistake. Rows are now skipped only when they have the wrong number of columns or a field that is not a number.
- **Combiners.** The counting and averaging jobs sum on the mapper side before the shuffle. For the averages the combiner passes on a sum and a count, since means of means would be wrong.
- **Top ten.** The two ranking jobs sent every record to one reducer, which sorted all of them. Each mapper now passes on only its own ten largest.
- **One corrected column.** `Part_D_Gas_2.py` as committed read the block size from the gas-limit column. Its 2022 output shows block sizes all the same (the first row is the 540-byte genesis block), so the output came from an earlier, correct version of the script. The job now reads the size column again.
- **A contract address as an option.** The gas job for one contract takes `--address`.
- **Tests,** which did not exist.

Two limits. I no longer have access to the cluster or its data, so the tidied jobs have been tested locally only and the outputs have not been regenerated. And `results_2022/a1_transactions_per_month.txt` has its keys as month and two-digit year, because that output predates a change to the script. `a1_note.txt` is my note on this from 2022.
