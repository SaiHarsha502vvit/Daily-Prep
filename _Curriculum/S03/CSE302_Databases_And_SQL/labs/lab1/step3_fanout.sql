-- Step 3: the number of enrolments and passed exam rows per student, two ways.
select s.sid, count(e.cid) as n_enrol, count(x.cid) as n_passed
from student s left join enrolment e on e.sid = s.sid
               left join exam x on x.sid = s.sid and x.grade <= 4.0
where s.sid in (1, 2, 5) group by s.sid order by s.sid;

select s.sid,
       (select count(*) from enrolment e where e.sid = s.sid) as n_enrol,
       (select count(*) from exam x where x.sid = s.sid and x.grade <= 4.0) as n_passed
from student s where s.sid in (1, 2, 5) order by s.sid;
