-- Step 2: a running balance with two transactions on the same day (account 1 of the sample data).
select seq, day, amount,
       sum(amount) over (order by day)                               as default_frame,
       sum(amount) over (order by day, seq)                          as day_then_seq
from txn where acct = 1 order by day, seq;
