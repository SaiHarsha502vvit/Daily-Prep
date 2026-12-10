-- Step 3: visit days of user 2 of the sample data contain a duplicate (day 2 twice).
select day, row_number() over (order by day) as rn, day - row_number() over (order by day) as grp
from visit where uid = 2 order by day;
select day, dense_rank() over (order by day) as dr, day - dense_rank() over (order by day) as grp
from visit where uid = 2 order by day;
