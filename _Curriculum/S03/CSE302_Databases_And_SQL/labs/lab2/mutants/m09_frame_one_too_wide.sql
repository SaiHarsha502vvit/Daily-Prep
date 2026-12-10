-- t10
select acct, seq, round(avg(amount) over (partition by acct order by seq rows between 3 preceding and current row), 2) from txn;
