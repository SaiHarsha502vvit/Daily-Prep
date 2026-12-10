-- t05
select cid, sid, attempt, grade from (select cid, sid, attempt, grade, rank() over (partition by cid order by grade) as rn from exam where grade is not null) t where rn <= 2;
