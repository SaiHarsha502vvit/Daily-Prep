-- t07
select uid, min(day), max(day), count(*) from (select uid, day, day - row_number() over (partition by uid order by day) as g from visit) t group by uid, g;
