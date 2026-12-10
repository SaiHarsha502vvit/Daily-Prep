-- t06
select acct, seq, day, amount, sum(amount) over (partition by acct order by day) from txn;
