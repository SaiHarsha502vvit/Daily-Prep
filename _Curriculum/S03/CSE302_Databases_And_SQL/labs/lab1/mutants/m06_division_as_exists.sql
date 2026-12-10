-- q10
select distinct e.sid from exam e join course c on c.cid = e.cid where c.pid = 1 and e.grade <= 4.0;
