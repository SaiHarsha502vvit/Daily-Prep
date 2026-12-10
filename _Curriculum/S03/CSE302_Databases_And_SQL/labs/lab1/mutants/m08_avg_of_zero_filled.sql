-- q13
select c.cid, count(*) filter (where e.sid is not null), count(e.grade), round(avg(coalesce(e.grade, 0)), 2) from course c left join exam e on e.cid = c.cid group by c.cid;
