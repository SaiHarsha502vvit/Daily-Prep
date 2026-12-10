-- t09
select cid, grade from (select cid, grade, row_number() over (partition by cid order by grade) as rn, count(*) over (partition by cid) as n from exam where grade is not null) t where rn = (n + 1) / 2;
