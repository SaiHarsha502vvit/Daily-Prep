-- Step 2: which professors teach no course?  Two queries that look the same.
select pid, name from professor where pid not in (select pid from course) order by pid;
select pid, name from professor p where not exists (select 1 from course c where c.pid = p.pid) order by pid;
