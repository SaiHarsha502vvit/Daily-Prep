-- q05
select s.sid, count(e.cid) from student s join enrolment e on e.sid = s.sid group by s.sid;
