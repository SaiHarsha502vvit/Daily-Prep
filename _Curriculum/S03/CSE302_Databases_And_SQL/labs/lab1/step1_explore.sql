-- Step 1: look at the data and run three queries you can check by hand.
select sid, name, major from student order by sid;
select cid, title, pid from course order by cid;
select s.name, e.cid, e.grade
from student s join exam e on e.sid = s.sid
where s.sid = 2 order by e.cid, e.attempt;
