-- t04
select cid, sid, best, dense_rank() over (partition by cid order by best) from (select cid, sid, min(grade) as best from exam where grade is not null group by cid, sid) t;
