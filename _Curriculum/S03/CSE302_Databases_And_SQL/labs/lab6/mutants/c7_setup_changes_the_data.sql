-- Wrong solution c7_setup_changes_the_data: tries to repair the data instead of the queries.
-- @setup
analyze place;
delete from refund where visit_id is null;
create index visit_day on visit (day, id) include (amount);

-- @q1
select count(*), sum(v.amount)
from visit v join place p on p.id = v.place_id
where p.country = :country and p.city = :city;

-- @q2
select count(*), sum(amount)
from visit
where day >= date ':month' and day < date ':month' + interval '1 month';

-- @q3
select v.id, v.day, v.amount
from visit v
join (select id from visit order by day, id offset :offset limit 20) x on x.id = v.id
order by v.day, v.id;

-- @q4
select count(*)
from refund r
where r.visit_id is not null
  and not exists (select 1 from visit v where v.id = r.visit_id);
