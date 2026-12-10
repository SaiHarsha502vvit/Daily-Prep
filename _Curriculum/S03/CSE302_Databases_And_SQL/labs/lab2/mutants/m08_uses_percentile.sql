-- t09
select cid, percentile_cont(0.5) within group (order by grade) from exam where grade is not null group by cid;
