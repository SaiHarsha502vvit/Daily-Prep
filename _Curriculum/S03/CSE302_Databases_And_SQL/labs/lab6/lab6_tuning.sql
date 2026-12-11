-- Lab 6, Part C: four slow queries.  Make each one cheap in PAGES without changing what it returns.
--
-- Tables:  place(id, country, city, name)   visit(id, place_id, day, amount)   refund(id, visit_id, amount)
-- Rules:   -- @setup may hold only CREATE INDEX (at most two in all), CREATE STATISTICS and ANALYZE.
--          Every query section holds exactly one SELECT (or WITH ... SELECT) and must return the same rows as the original
--          on every dataset, including datasets you have not seen.  :country, :city, :month and :offset are replaced by
--          the grader with the constants of the dataset it uses: keep them in your queries, never write the numbers.
--          The grader measures shared + temp blocks of EXPLAIN (ANALYZE, BUFFERS) for each query.

-- @setup
-- your CREATE INDEX / CREATE STATISTICS / ANALYZE statements here


-- @q1
select count(*), sum(v.amount)
from visit v join place p on p.id = v.place_id
where p.country = :country and p.city = :city;


-- @q2
select count(*), sum(amount)
from visit
where date_trunc('month', day) = date ':month';


-- @q3
select id, day, amount
from visit
order by day, id
offset :offset limit 20;


-- @q4
select count(*)
from refund r
where r.visit_id not in (select id from visit);
