-- q11
select s.sid, coalesce(sum(c.credits), 0) from student s left join exam x on x.sid = s.sid and x.grade <= 4.0 left join course c on c.cid = x.cid group by s.sid;
