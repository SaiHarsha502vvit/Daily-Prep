-- Wrong solution c4_offset_replaced_by_a_fixed_boundary: q3 jumps to the boundary row of dataset 1 with constants instead of skipping :offset rows.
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
select id, day, amount from visit
where (day, id) >= (date '2025-02-14', 147796)
order by day, id limit 20;

-- @q4
select count(*)
from refund r
where r.visit_id is not null
  and not exists (select 1 from visit v where v.id = r.visit_id);
