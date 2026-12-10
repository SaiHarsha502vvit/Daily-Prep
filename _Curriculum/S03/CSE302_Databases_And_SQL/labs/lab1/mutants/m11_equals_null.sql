-- q03
select distinct coalesce(major, 'undeclared') from student where major = major or major = null;
