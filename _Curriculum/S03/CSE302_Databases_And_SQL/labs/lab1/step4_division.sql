-- Step 4: "passed every course of professor P" as a double negation: no course of P exists that the student has not passed.
select s.sid, s.name from student s
where not exists (select 1 from course c where c.pid = 3
                  and not exists (select 1 from exam e where e.sid = s.sid and e.cid = c.cid and e.grade <= 4.0))
order by s.sid;
-- professor 4 teaches nothing: what does the same query say?
select count(*) as students_qualifying from student s
where not exists (select 1 from course c where c.pid = 4
                  and not exists (select 1 from exam e where e.sid = s.sid and e.cid = c.cid and e.grade <= 4.0));
