-- t09
select cid, avg(grade) from exam where grade is not null group by cid;
