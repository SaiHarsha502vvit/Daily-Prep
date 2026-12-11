-- Wrong solution c1_not_exists_forgets_the_null_refunds: NOT EXISTS without "visit_id is not null": refunds without a visit are counted, NOT IN never counted them.
-- @setup
analyze place;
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
where not exists (select 1 from visit v where v.id = r.visit_id);
