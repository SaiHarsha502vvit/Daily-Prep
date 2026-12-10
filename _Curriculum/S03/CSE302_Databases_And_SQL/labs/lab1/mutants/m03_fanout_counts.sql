-- q12
select s.sid, count(e.cid), count(x.cid) from student s left join enrolment e on e.sid = s.sid left join exam x on x.sid = s.sid and x.grade <= 4.0 group by s.sid;
