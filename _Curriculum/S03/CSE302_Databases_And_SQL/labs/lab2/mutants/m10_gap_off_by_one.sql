-- t08
select uid, prev, day from (select uid, day, lag(day) over (partition by uid order by day) as prev from (select distinct uid, day from visit) v) t where day - prev > 1;
