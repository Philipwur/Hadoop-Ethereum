"""Run every job on a few made-up rows and check the result.

The jobs run with mrjob's inline runner, so no Hadoop is needed. The expected
figures are worked out here directly from the rows, without the job code.

    python -m pytest
"""
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))

from a1_transactions_per_month import TransactionsPerMonth          # noqa: E402
from a2_mean_value_per_month import MeanValuePerMonth                # noqa: E402
from b1_value_per_address import ValuePerAddress                     # noqa: E402
from b2_join_contracts import JoinContracts                          # noqa: E402
from b3_top10_contracts import Top10Contracts                        # noqa: E402
from c1_size_per_miner import SizePerMiner                           # noqa: E402
from c2_top10_miners import Top10Miners                              # noqa: E402
from d_fork_daily_gas import ForkDailyGas                            # noqa: E402
from d_gas1_mean_gas_price_per_month import MeanGasPricePerMonth     # noqa: E402
from d_gas2_block_size_and_gas_per_month import BlockSizeAndGasPerMonth  # noqa: E402
from d_gas3_contract_gas_per_month import ContractGasPerMonth        # noqa: E402

# block_number, from_address, to_address, value, gas, gas_price, block_timestamp
TRANSACTIONS = [
    (1, "0xa", "0xc1", 100, 21000, 50, 1438214400),      # 30 Jul 2015
    (2, "0xa", "0xc1", 300, 21000, 70, 1438300800),      # 31 Jul 2015
    (3, "0xb", "0xu1", 500, 90000, 20, 1514764800),      # 1 Jan 2018
    (4, "0xb", "0xc2", 10**26, 60000, 10, 1550966400),   # 24 Feb 2019, value beyond 64 bits
    (5, "0xa", "0xc2", 7, 40000, 30, 1550970000),        # 24 Feb 2019
    (6, "0xa", "0xc1", 9, 50000, 40, 1551398400),        # 1 Mar 2019
]

# number, hash, miner, difficulty, size, gas_limit, gas_used, timestamp, transaction_count
BLOCKS = [
    (1, "0xh1", "0xm1", 17, 600, 5000, 0, 1438214400, 0),
    (2, "0xh2", "0xm1", 17, 640, 5000, 0, 1438300800, 0),
    (3, "0xh3", "0xm2", 99, 30000, 8000000, 7900000, 1514764800, 150),
    (4, "0xh4", "0xm1", 99, 20000, 8000000, 6100000, 1514768400, 90),
]

# address, is_erc20, is_erc721, block_number, block_timestamp
CONTRACTS = [
    ("0xc1", "false", "false", 1, 1438214400),
    ("0xc2", "true", "false", 4, 1550966400),
    ("0xc3", "false", "false", 5, 1550970000),           # never receives anything
]


def month(timestamp):
    stamp = datetime.fromtimestamp(timestamp, timezone.utc)
    return (f"{stamp.year}", f"{stamp.month:02d}")


def day(timestamp):
    stamp = datetime.fromtimestamp(timestamp, timezone.utc)
    return (f"{stamp.year}", f"{stamp.month:02d}", f"{stamp.day:02d}")


def write_csv(path, rows, extra_lines=()):
    lines = [",".join(str(field) for field in row) for row in rows]
    path.write_text("\n".join([*extra_lines, *lines]) + "\n")
    return path


def write_output(path, pairs):
    """Write key-value pairs the way a job writes its output."""
    path.write_text("".join(f"{json.dumps(k)}\t{json.dumps(v)}\n" for k, v in pairs))
    return path


def run(job_class, *paths, args=()):
    job = job_class(args=["-r", "inline", "--no-conf", *args, *map(str, paths)])
    with job.make_runner() as runner:
        runner.run()
        output = list(job.parse_output(runner.cat_output()))
    return [(tuple(k) if isinstance(k, list) else k, v) for k, v in output]


@pytest.fixture
def transactions(tmp_path):
    # A header and a short row, which every job has to skip.
    junk = ["block_number,from_address,to_address,value,gas,gas_price,block_timestamp",
            "1,2,3"]
    return write_csv(tmp_path / "transactions.csv", TRANSACTIONS, junk)


@pytest.fixture
def blocks(tmp_path):
    junk = ["number,hash,miner,difficulty,size,gas_limit,gas_used,timestamp,transaction_count"]
    return write_csv(tmp_path / "blocks.csv", BLOCKS, junk)


@pytest.fixture
def contracts(tmp_path):
    return write_csv(tmp_path / "contracts.csv", CONTRACTS)


def test_a1_transactions_per_month(transactions):
    expected = defaultdict(int)
    for row in TRANSACTIONS:
        expected[month(row[6])] += 1
    assert dict(run(TransactionsPerMonth, transactions)) == expected


def test_a2_mean_value_per_month(transactions):
    values = defaultdict(list)
    for row in TRANSACTIONS:
        values[month(row[6])].append(row[3])
    result = dict(run(MeanValuePerMonth, transactions))
    assert result.keys() == values.keys()
    for key, vals in values.items():
        assert result[key] == pytest.approx(sum(vals) / len(vals))


def test_b_chain_finds_the_contracts(transactions, contracts, tmp_path):
    received = defaultdict(int)
    for row in TRANSACTIONS:
        received[row[2]] += row[3]

    totals = run(ValuePerAddress, transactions)
    assert dict(totals) == received                     # includes the 10**26 value

    joined = run(JoinContracts, contracts, write_output(tmp_path / "b1.txt", totals))
    assert dict(joined) == {"0xc1": received["0xc1"], "0xc2": received["0xc2"]}

    top = run(Top10Contracts, write_output(tmp_path / "b2.txt", joined))
    assert top == [("0xc2", received["0xc2"]), ("0xc1", received["0xc1"])]


def test_c_chain_ranks_the_miners(blocks, tmp_path):
    mined = defaultdict(int)
    for row in BLOCKS:
        mined[row[2]] += row[4]

    totals = run(SizePerMiner, blocks)
    assert dict(totals) == mined

    top = run(Top10Miners, write_output(tmp_path / "c1.txt", totals))
    assert top == sorted(mined.items(), key=lambda item: item[1], reverse=True)


def test_top10_keeps_ten_in_order(tmp_path):
    pairs = [(f"0x{i:02d}", i * 1000) for i in range(1, 26)]
    top = run(Top10Contracts, write_output(tmp_path / "many.txt", pairs))
    assert top == sorted(pairs, key=lambda item: item[1], reverse=True)[:10]


def test_d_fork_keeps_february_and_march_2019(transactions):
    days = defaultdict(list)
    for row in TRANSACTIONS:
        if month(row[6]) in {("2019", "02"), ("2019", "03")}:
            days[day(row[6])].append(row)
    result = dict(run(ForkDailyGas, transactions))
    assert result.keys() == days.keys()
    for key, rows in days.items():
        total_gas, mean_price, count = result[key]
        assert total_gas == sum(row[4] for row in rows)
        assert mean_price == pytest.approx(sum(row[5] for row in rows) / len(rows))
        assert count == len(rows)


def test_d_gas1_mean_gas_price_per_month(transactions):
    prices = defaultdict(list)
    for row in TRANSACTIONS:
        prices[month(row[6])].append(row[5])
    result = dict(run(MeanGasPricePerMonth, transactions))
    assert result.keys() == prices.keys()
    for key, vals in prices.items():
        assert result[key] == pytest.approx(sum(vals) / len(vals))


def test_d_gas2_block_size_and_gas_per_month(blocks):
    months = defaultdict(list)
    for row in BLOCKS:
        months[month(row[7])].append(row)
    result = dict(run(BlockSizeAndGasPerMonth, blocks))
    assert result.keys() == months.keys()
    for key, rows in months.items():
        mean_size, mean_gas = result[key]
        assert mean_size == pytest.approx(sum(row[4] for row in rows) / len(rows))
        assert mean_gas == pytest.approx(sum(row[6] for row in rows) / len(rows))


def test_d_gas3_follows_one_contract(transactions):
    months = defaultdict(list)
    for row in TRANSACTIONS:
        if row[2] == "0xc1":
            months[month(row[6])].append(row[4])
    result = dict(run(ContractGasPerMonth, transactions, args=["--address", "0xc1"]))
    assert result.keys() == months.keys()
    for key, gas in months.items():
        count, total, mean = result[key]
        assert (count, total) == (len(gas), sum(gas))
        assert mean == pytest.approx(sum(gas) / len(gas))
