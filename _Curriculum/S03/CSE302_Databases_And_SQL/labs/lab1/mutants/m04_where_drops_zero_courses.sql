-- q09
select c.cid, count(distinct e.sid) from course c join exam e on e.cid = c.cid where e.grade <= 4.0 group by c.cid;
