-- The two extra tables of Lab 2, with the small sample used in the steps (the grader uses the same sample for its
-- 'university' dataset).  Load after data/university.sql:  python pgcourse.py run lab2/extra.sql lab
drop table if exists txn, visit;
create table txn   (acct int not null, seq int not null, day int not null, amount int not null, primary key (acct, seq));
create table visit (uid int not null, day int not null);
insert into txn values (1,1,1,40), (1,2,1,-15), (1,3,2,25), (2,1,3,100), (2,2,5,-30);
insert into visit values (1,1), (1,2), (1,3), (1,6), (2,2), (2,2), (2,3);
