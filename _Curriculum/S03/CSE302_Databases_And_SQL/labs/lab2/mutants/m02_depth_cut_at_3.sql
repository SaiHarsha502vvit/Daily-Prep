-- t03
with recursive w(cid, req, steps) as (select cid, req, 1 from prereq union select w.cid, p.req, w.steps + 1 from w join prereq p on p.cid = w.req where w.steps < 3) select cid, req, min(steps) from w group by cid, req;
