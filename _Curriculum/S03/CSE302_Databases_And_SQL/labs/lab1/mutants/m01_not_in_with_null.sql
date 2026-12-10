-- q07
select pid from professor where pid not in (select pid from course);
